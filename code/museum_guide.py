"""
museum_guide.py
===============
Main model for the **Raclin Murphy Museum of Art** gallery-guide assistant.

This is the production RAG (Retrieval-Augmented Generation) model, extracted from
the Colab research notebook with all evaluation/judging and demo code removed. It
does two things and nothing else:

  1. Builds a vector database from the museum spreadsheet (one row -> one record).
  2. Answers a visitor's question using only those records, with citations.

It is written as an importable module with no work done at import time, so a web
app / UI can construct one `MuseumGuide`, build it once, and reuse it per request:

    from museum_guide import MuseumGuide
    guide = MuseumGuide().build()          # loads data + embeds once (slow, do at startup)
    print(guide.ask("Where is the chapel?"))        # fast, call per request
    payload = guide.answer("Who painted A Mayan Prince?")  # dict: answer + sources

Requirements (see requirements.txt):
    langchain, langchain-core, langchain-openai, langchain-chroma, chromadb,
    openpyxl, pandas

Environment:
    OPENAI_API_KEY   required. Your OpenAI key (read automatically by LangChain).
    MUSEUM_DATASET   optional. Path to the .xlsx; defaults to the file sitting
                     next to this module.
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Optional

import pandas as pd
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_core.messages import SystemMessage, HumanMessage

# --------------------------------------------------------------------------- #
# Configuration (change the dataset or model here — nothing else needs editing)
# --------------------------------------------------------------------------- #

#: Default dataset path: env override, else the spreadsheet beside this file.
DEFAULT_SPREADSHEET = os.environ.get(
    "MUSEUM_DATASET",
    str(Path(__file__).resolve().parent.parent / "data" / "Raclin_Murphy_Museum_Galleries_Dataset.xlsx"),
)

GENERATOR_MODEL = "gpt-5.4-mini"          # writes the replies
EMBEDDING_MODEL = "text-embedding-3-small"  # turns text into vectors for search
DEFAULT_K = 6                             # how many records to retrieve per question
COLLECTION_NAME = "museum"

# Which sheets to load, and which columns become the (title, locator) label the
# model cites. Each sheet has two banner rows + a blank row before its real
# header, which is why header=3. To point at different data, edit this list.
SHEETS = [
    {"sheet": "Artworks",                   "header": 3, "title_col": "Title",                   "locator_cols": ["Gallery (assigned)", "Accession No."]},
    {"sheet": "Galleries",                  "header": 3, "title_col": "Gallery",                 "locator_cols": ["Level"]},
    {"sheet": "Exhibitions",                "header": 3, "title_col": "Title",                   "locator_cols": ["Status", "Open", "Close"]},
    {"sheet": "Floor Plan Directory",       "header": 3, "title_col": "Space",                   "locator_cols": ["Floor", "Position on floor"]},
    {"sheet": "Wayfinding",                 "header": 3, "title_col": "Subject",                 "locator_cols": ["Type"]},
    {"sheet": "Themes (Marble portfolios)", "header": 3, "title_col": "Theme / Sub-collection",  "locator_cols": ["Gallery"]},
]

#: Standing instructions sent first in every call.
SYSTEM_PROMPT = (
    "You are a gallery guide for the Raclin Murphy Museum of Art at the University of Notre Dame. "
    "Answer using only the collection records you are given, and cite them as (title, locator). "
    "If the records don't cover it, say so. Keep replies to three sentences."
)


# --------------------------------------------------------------------------- #
# Data loading
# --------------------------------------------------------------------------- #

def _row_to_text(row, cols) -> str:
    """One record -> one readable passage: every non-empty 'Column: value' line."""
    return "\n".join(
        f"{c}: {row[c]}"
        for c in cols
        if c != "#" and pd.notna(row[c]) and str(row[c]).strip()
    )


def build_documents(spreadsheet: str = DEFAULT_SPREADSHEET, sheets=SHEETS) -> list[Document]:
    """Turn each spreadsheet row into a LangChain Document with title/locator metadata."""
    if not Path(spreadsheet).exists():
        raise FileNotFoundError(
            f"Dataset not found: {spreadsheet}\n"
            "Place the museum .xlsx beside this module, or set the MUSEUM_DATASET "
            "environment variable to its path."
        )
    docs: list[Document] = []
    for spec in sheets:
        df = pd.read_excel(spreadsheet, sheet_name=spec["sheet"], header=spec["header"]).dropna(how="all")
        cols = list(df.columns)
        for _, row in df.iterrows():
            title = str(row.get(spec["title_col"], "")).strip()
            if not title or title.lower() == "nan":          # skip blank rows
                continue
            locator = ", ".join(
                str(row[c]).strip()
                for c in spec["locator_cols"]
                if c in df.columns and pd.notna(row[c]) and str(row[c]).strip()
            )
            docs.append(
                Document(
                    page_content=_row_to_text(row, cols),
                    metadata={"title": title, "locator": locator or spec["sheet"]},
                )
            )
    return docs


# --------------------------------------------------------------------------- #
# The model
# --------------------------------------------------------------------------- #

class MuseumGuide:
    """Retrieval-augmented gallery guide. Build once, then call ask()/answer() per question."""

    def __init__(
        self,
        spreadsheet: str = DEFAULT_SPREADSHEET,
        k: int = DEFAULT_K,
        generator_model: str = GENERATOR_MODEL,
        embedding_model: str = EMBEDDING_MODEL,
        collection_name: str = COLLECTION_NAME,
        persist_directory: Optional[str] = None,
        api_key: Optional[str] = None,
    ):
        self.spreadsheet = spreadsheet
        self.k = k
        self.generator_model = generator_model
        self.embedding_model = embedding_model
        self.collection_name = collection_name
        self.persist_directory = persist_directory

        if api_key:
            os.environ["OPENAI_API_KEY"] = api_key

        self._system = SystemMessage(SYSTEM_PROMPT)
        self._llm = None
        self._embeddings = None
        self._collection: Optional[Chroma] = None

    # -- construction ------------------------------------------------------- #

    def build(self) -> "MuseumGuide":
        """Load the dataset, embed every record, and ready the vector store. Call once."""
        if not os.environ.get("OPENAI_API_KEY"):
            raise RuntimeError(
                "OPENAI_API_KEY is not set. Export it, or pass api_key=... to MuseumGuide()."
            )
        # temperature=0 -> the model picks its most likely words (reproducible replies).
        self._llm = ChatOpenAI(model=self.generator_model, temperature=0)
        self._embeddings = OpenAIEmbeddings(model=self.embedding_model)

        docs = build_documents(self.spreadsheet)
        self._collection = Chroma.from_documents(
            docs,
            embedding=self._embeddings,
            collection_name=self.collection_name,
            persist_directory=self.persist_directory,  # None = in-memory, rebuilt each run
        )
        return self

    def _ensure_built(self) -> None:
        if self._collection is None:
            self.build()

    @property
    def record_count(self) -> int:
        self._ensure_built()
        return self._collection._collection.count()

    # -- retrieval + answering --------------------------------------------- #

    def search(self, question: str, k: Optional[int] = None) -> list[Document]:
        """Return the k records closest in meaning to the question (the 'R' in RAG)."""
        self._ensure_built()
        return self._collection.similarity_search(question, k=k or self.k)

    @staticmethod
    def format_records(docs: list[Document]) -> str:
        """Label each record with its title and locator so the model can cite it."""
        return "\n\n".join(f"[{d.metadata['title']}, {d.metadata['locator']}] {d.page_content}" for d in docs)

    def ask(self, question: str, k: Optional[int] = None) -> str:
        """Retrieve, then answer in one LLM call. Returns the answer text with citations."""
        self._ensure_built()
        docs = self.search(question, k=k)
        reply = self._llm.invoke([
            self._system,
            SystemMessage("Collection records:\n" + self.format_records(docs)),
            HumanMessage(question),
        ])
        return reply.content

    def answer(self, question: str, k: Optional[int] = None) -> dict:
        """Like ask(), but returns a UI-friendly dict with the answer and its sources."""
        self._ensure_built()
        docs = self.search(question, k=k)
        reply = self._llm.invoke([
            self._system,
            SystemMessage("Collection records:\n" + self.format_records(docs)),
            HumanMessage(question),
        ])
        return {
            "question": question,
            "answer": reply.content,
            "sources": [{"title": d.metadata["title"], "locator": d.metadata["locator"]} for d in docs],
        }


# --------------------------------------------------------------------------- #
# Singleton helper (handy for web frameworks: build once, reuse across requests)
# --------------------------------------------------------------------------- #

_GUIDE: Optional[MuseumGuide] = None


def get_guide() -> MuseumGuide:
    """Return a process-wide, already-built MuseumGuide, constructing it on first call."""
    global _GUIDE
    if _GUIDE is None:
        _GUIDE = MuseumGuide().build()
    return _GUIDE


# --------------------------------------------------------------------------- #
# Minimal manual check (not an eval): `python museum_guide.py "your question"`
# --------------------------------------------------------------------------- #

if __name__ == "__main__":
    import sys

    guide = MuseumGuide().build()
    print(f"[museum_guide] {guide.record_count:,} records loaded from {guide.spreadsheet}")
    q = " ".join(sys.argv[1:]) or "What African artworks are in the collection?"
    print(f"\nYOU:   {q}")
    print(f"GUIDE: {guide.ask(q)}")
