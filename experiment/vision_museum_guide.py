"""
experiments/vision_museum_guide.py
==================================
EXPERIMENT: add on-demand image-to-text (vision) to the museum guide.

The production `museum_guide.py` is text-only: it embeds the spreadsheet rows and
answers from that text, so it cannot actually *look* at an artwork. That is why the
guide could not answer "what colours are used in *Spring*?" (a documented failure
case in CLAUDE.md) — the colours were never written down in the records.

This module extends the real `MuseumGuide` with a cheap router that decides, per
question, whether the answer needs the picture:

    normal question ("Who painted Spring?", "Where is the chapel?")
        -> text RAG, exactly as before (no image, no extra cost)

    visual question ("What colours are in Spring?", "What is depicted?")
        -> retrieve the artwork, then show its official museum JPEG to a vision
           model and answer from what is actually visible.

The vision call only fires when (a) the question is about appearance AND (b) the
retrieved record actually has an image, so the expensive step runs on a small
fraction of questions. Everything else — data loading, retrieval, citations — is
inherited unchanged from the production module.

This is deliberately a sibling of two existing pieces:
  * `code/add_image_captions.py` does the SAME looking, but *offline/in bulk*,
    writing descriptions into the sheet ahead of time. That is the pre-bake
    approach; this is the live, only-when-asked approach. They can coexist:
    if a row already has a description, text RAG may answer without any vision call.

Run it from Google Colab (where the museum image URLs are reachable). See the
companion notebook `Museum_Guide_Vision_Experiment.ipynb`.

Environment:
    OPENAI_API_KEY   required (same key the main guide uses).
    VISION_MODEL     optional; defaults to a small vision-capable model.
"""
from __future__ import annotations

import os
import re
import sys
from pathlib import Path
from typing import Optional

import pandas as pd
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_core.messages import SystemMessage, HumanMessage

# Make the root-level museum_guide.py importable whether this file is run from the
# repo root or from inside experiments/.
_REPO_ROOT = Path(__file__).resolve().parent.parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from museum_guide import MuseumGuide, SHEETS, DEFAULT_SPREADSHEET, _row_to_text  # noqa: E402

# --------------------------------------------------------------------------- #
# Configuration
# --------------------------------------------------------------------------- #

#: Column in the Artworks sheet holding the picture to look at.
IMG_COL = "Primary Image (JPEG URL)"
#: Column that may already hold a written description (filled by add_image_captions.py).
VISUAL_DESC_COL = "Visual Description (colours & appearance)"
ACCESSION_COL = "Accession No."

#: Any vision-capable model works. gpt-4o-mini is what code/add_image_captions.py
#: already uses in this repo, so it is the safe default; override with the env var
#: VISION_MODEL to try another (e.g. a newer multimodal model).
VISION_MODEL = os.environ.get("VISION_MODEL", "gpt-4o-mini")

#: Cap the image's longest side (pixels) when the host supports IIIF resizing.
#: Smaller image -> fewer vision tokens -> cheaper and faster, with no real loss
#: for colour/subject questions.
VISION_MAX_PX = 800

#: Words/phrases that clearly ask about how something *looks*. This is the free,
#: first-pass gate. It is tuned CONSERVATIVELY on purpose: a wrong "yes" spends a
#: vision call, so ambiguous words that also appear in factual questions ("painted"
#: as in "who painted it", "figure", "picture") are deliberately left out. For higher
#: recall on odd phrasings, flip use_llm_router=True (a cheap text-only classifier).
_VISUAL_HINTS = (
    "color", "colour", "colors", "colours", "colored", "coloured",
    "depict", "depicts", "depicting", "depicted", "portray", "portrays",
    "portrayed", "appearance", "palette", "hue", "hues", "shade", "shades",
    "shading", "background", "foreground", "composition", "wearing",
    "look like", "looks like", "looked like", "what is shown", "what's shown",
    "visually",
)
_VISUAL_RE = re.compile(r"\b(" + "|".join(re.escape(w) for w in _VISUAL_HINTS) + r")\b", re.I)


def is_visual_question(question: str) -> bool:
    """True if the wording suggests the answer depends on seeing the artwork."""
    return bool(_VISUAL_RE.search(question or ""))


def shrink_iiif(url: str, max_px: int = VISION_MAX_PX) -> str:
    """If this is a Notre Dame IIIF image URL, ask the server for a smaller copy.

    IIIF Image API path is .../{region}/{size}/{rotation}/{quality}.{format}. We swap
    a 'full/full' (or 'full/max') size segment for 'full/!max,max' (fit within a box).
    Non-IIIF URLs (e.g. curated /assets/.../fullsize/*.jpg) are returned unchanged.
    """
    if "iiif" not in url:
        return url
    for seg in ("/full/full/", "/full/max/"):
        if seg in url:
            return url.replace(seg, f"/full/!{max_px},{max_px}/")
    return url


# --------------------------------------------------------------------------- #
# Image-aware document loading (adds the picture URL to each record's metadata)
# --------------------------------------------------------------------------- #

def build_vision_documents(spreadsheet: str = DEFAULT_SPREADSHEET, sheets=SHEETS) -> list[Document]:
    """Same records as the production build_documents(), but Artworks rows also carry
    image_url / visual_desc / accession in their metadata, so the router can find the
    picture for a retrieved artwork."""
    if not Path(spreadsheet).exists():
        raise FileNotFoundError(f"Dataset not found: {spreadsheet}")
    docs: list[Document] = []
    for spec in sheets:
        df = pd.read_excel(spreadsheet, sheet_name=spec["sheet"], header=spec["header"]).dropna(how="all")
        cols = list(df.columns)
        for _, row in df.iterrows():
            title = str(row.get(spec["title_col"], "")).strip()
            if not title or title.lower() == "nan":
                continue
            locator = ", ".join(
                str(row[c]).strip()
                for c in spec["locator_cols"]
                if c in df.columns and pd.notna(row[c]) and str(row[c]).strip()
            )
            meta = {"title": title, "locator": locator or spec["sheet"]}
            if IMG_COL in df.columns and pd.notna(row[IMG_COL]) and str(row[IMG_COL]).startswith("http"):
                meta["image_url"] = str(row[IMG_COL]).strip()
            if VISUAL_DESC_COL in df.columns and pd.notna(row[VISUAL_DESC_COL]) and str(row[VISUAL_DESC_COL]).strip():
                meta["visual_desc"] = str(row[VISUAL_DESC_COL]).strip()
            if ACCESSION_COL in df.columns and pd.notna(row[ACCESSION_COL]) and str(row[ACCESSION_COL]).strip():
                meta["accession"] = str(row[ACCESSION_COL]).strip()
            docs.append(Document(page_content=_row_to_text(row, cols), metadata=meta))
    return docs


# --------------------------------------------------------------------------- #
# The guide
# --------------------------------------------------------------------------- #

class VisionMuseumGuide(MuseumGuide):
    """MuseumGuide that can look at an artwork when (and only when) the question needs it.

        guide = VisionMuseumGuide().build()
        guide.ask("What colours are used in Spring?")   # -> vision path
        guide.ask("Who painted Spring?")                # -> text path, no image
        guide.last_route                                # 'vision' or 'text'
    """

    def __init__(self, *args, vision_model: str = VISION_MODEL,
                 use_llm_router: bool = False, **kwargs):
        super().__init__(*args, **kwargs)
        self.vision_model = vision_model
        #: If True, ask a cheap TEXT-only LLM to judge whether the image is needed,
        #: instead of the keyword gate. More robust on odd phrasings; still no image
        #: tokens, so still cheap. Default False keeps it keyword-only (zero cost).
        self.use_llm_router = use_llm_router
        self._vision_client = None
        #: Set after each ask()/answer() so you can see/track which path ran.
        self.last_route: Optional[str] = None

    # -- construction: embed the image-aware documents --------------------- #

    def build(self) -> "VisionMuseumGuide":
        if not os.environ.get("OPENAI_API_KEY"):
            raise RuntimeError("OPENAI_API_KEY is not set. Export it, or pass api_key=...")
        self._llm = ChatOpenAI(model=self.generator_model, temperature=0)
        self._embeddings = OpenAIEmbeddings(model=self.embedding_model)
        docs = build_vision_documents(self.spreadsheet)
        self._collection = Chroma.from_documents(
            docs,
            embedding=self._embeddings,
            collection_name=self.collection_name,
            persist_directory=self.persist_directory,
        )
        return self

    # -- routing ----------------------------------------------------------- #

    def _vision(self):
        if self._vision_client is None:
            from openai import OpenAI
            self._vision_client = OpenAI()
        return self._vision_client

    @staticmethod
    def _first_image_doc(docs: list[Document]) -> Optional[Document]:
        for d in docs:
            if d.metadata.get("image_url"):
                return d
        return None

    def needs_vision(self, question: str, docs: list[Document]) -> bool:
        """Decide whether to spend a vision call. Requires both an appearance-type
        question and a retrieved record that actually has an image."""
        if self._first_image_doc(docs) is None:
            return False
        if self.use_llm_router:
            return self._llm_router(question)
        return is_visual_question(question)

    def _llm_router(self, question: str) -> bool:
        """Optional text-only classifier (no image sent, so cheap)."""
        r = self._llm.invoke([
            SystemMessage(
                "Answer with exactly 'yes' or 'no'. Does answering this museum question "
                "require LOOKING AT the artwork's image — its colours, what is depicted, "
                "or its composition? Facts such as artist, date, medium, dimensions, "
                "location, donor, or credit line are 'no'."),
            HumanMessage(question),
        ])
        return r.content.strip().lower().startswith("y")

    # -- answering --------------------------------------------------------- #

    def answer_visual(self, question: str, doc: Document) -> str:
        """Show one artwork's image to the vision model and answer from what is visible."""
        url = shrink_iiif(doc.metadata["image_url"])
        title = doc.metadata.get("title", "")
        r = self._vision().chat.completions.create(
            model=self.vision_model, max_tokens=220, temperature=0,
            messages=[{"role": "user", "content": [
                {"type": "text", "text": (
                    "You are a gallery guide for the Raclin Murphy Museum of Art at the "
                    f"University of Notre Dame. The artwork shown is titled '{title}'. "
                    "Look at the image and answer the visitor's question in 1-3 plain "
                    "sentences, describing ONLY what you can actually see (dominant "
                    "colours, subject, composition). Do not invent facts that are not "
                    "visible. If the image does not show the answer, say so.\n\n"
                    f"Question: {question}")},
                {"type": "image_url", "image_url": {"url": url}},
            ]}],
        )
        return r.choices[0].message.content.strip()

    def _respond(self, question: str, docs: list[Document]) -> tuple[str, str]:
        """Return (route, answer_text), reusing already-retrieved docs."""
        if self.needs_vision(question, docs):
            doc = self._first_image_doc(docs)
            if doc is not None:
                ans = self.answer_visual(question, doc)
                cite = f"({doc.metadata.get('title', '')}, {doc.metadata.get('locator', '')})"
                return "vision", f"{ans} {cite}"
        # text RAG — identical to the parent, but reuse the docs we already have
        reply = self._llm.invoke([
            self._system,
            SystemMessage("Collection records:\n" + self.format_records(docs)),
            HumanMessage(question),
        ])
        return "text", reply.content

    def ask(self, question: str, k: Optional[int] = None) -> str:
        self._ensure_built()
        docs = self.search(question, k=k)
        route, text = self._respond(question, docs)
        self.last_route = route
        return text

    def answer(self, question: str, k: Optional[int] = None) -> dict:
        self._ensure_built()
        docs = self.search(question, k=k)
        route, text = self._respond(question, docs)
        self.last_route = route
        out = {
            "question": question,
            "answer": text,
            "route": route,  # 'vision' or 'text' — handy for cost tracking
            "sources": [{"title": d.metadata["title"], "locator": d.metadata["locator"]} for d in docs],
        }
        if route == "vision":
            doc = self._first_image_doc(docs)
            out["image_used"] = doc.metadata.get("image_url") if doc else None
        return out


# --------------------------------------------------------------------------- #
# Manual check:  python experiments/vision_museum_guide.py "your question"
# --------------------------------------------------------------------------- #

if __name__ == "__main__":
    guide = VisionMuseumGuide().build()
    print(f"[vision guide] {guide.record_count:,} records loaded")

    demos = sys.argv[1:] or [
        "What colours are used in Spring by Natalia Goncharova?",  # -> vision
        "Who painted Spring?",                                     # -> text
    ]
    for q in demos:
        print(f"\nYOU:   {q}")
        print(f"GUIDE: {guide.ask(q)}")
        print(f"       [route: {guide.last_route}]")
