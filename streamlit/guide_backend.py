"""
guide_backend.py
================
The glue between the web layer (``app.py``) and the model (``museum_guide.py``).

It exposes one thing the web app cares about::

    backend = GuideBackend()
    payload = backend.answer("Where is the chapel?")
    # -> {"answer": "...", "sources": [{title, locator, image_url, marble_url, ...}], "mode": "live"|"demo"}

Two things happen here that the bare model doesn't do:

  1. **Source enrichment.** ``MuseumGuide`` cites sources as (title, locator). This
     layer looks each one up in the dataset and attaches a thumbnail, a Marble
     link, the artist/date, etc., so the UI can show rich source cards.

  2. **Demo fallback.** If there is no OPENAI_API_KEY (or MUSEUM_GUIDE_DEMO=1),
     the real model can't run. Instead of failing, we answer with a lightweight
     keyword retriever over the same records — no embeddings, no LLM, no cost.
     Demo answers are clearly labelled so nobody mistakes them for the real model.
"""
from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Optional

HERE = Path(__file__).resolve().parent
DEMO_DATA = HERE / "static" / "demo_data.json"

_WORD = re.compile(r"[a-z0-9]+")
# Words too common to help keyword matching.
_STOP = {
    "the", "a", "an", "of", "in", "on", "at", "is", "are", "was", "were", "and",
    "or", "to", "for", "with", "by", "what", "which", "who", "whom", "where",
    "when", "how", "why", "do", "does", "did", "can", "could", "i", "me", "my",
    "you", "your", "it", "this", "that", "these", "those", "there", "here",
    "about", "any", "some", "from", "as", "be", "have", "has", "show", "tell",
    "find", "see", "near", "around", "please", "art", "artwork", "museum",
}


def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", (s or "").strip().lower()).strip(" .,:;!?")


def _tokens(s: str) -> list[str]:
    return [w for w in _WORD.findall((s or "").lower()) if w not in _STOP and len(w) > 1]


class EnrichmentIndex:
    """Look up the display extras (image, link, artist...) for a cited source."""

    def __init__(self, records: list[dict]):
        self._by_title: dict[str, list[dict]] = {}
        for r in records:
            self._by_title.setdefault(_norm(r["title"]), []).append(r)

    def enrich(self, title: str, locator: str = "") -> dict:
        cands = self._by_title.get(_norm(title), [])
        if not cands:
            return {}
        # Prefer a candidate whose locator overlaps (disambiguates duplicate titles),
        # then one that actually has an image.
        loc = _norm(locator)
        best = None
        if loc:
            for c in cands:
                if _norm(c["locator"]) == loc or any(p and p in loc for p in _norm(c["locator"]).split(", ")):
                    best = c
                    break
        if best is None:
            best = next((c for c in cands if c.get("image_url")), cands[0])
        return {
            "kind": best.get("kind", ""),
            "artist": best.get("artist", ""),
            "date": best.get("date", ""),
            "image_url": best.get("image_url", ""),
            "thumb_url": best.get("thumb_url", ""),
            "marble_url": best.get("url", "") if best.get("kind") == "artwork" else "",
            "page_url": best.get("url", "") if best.get("kind") != "artwork" else "",
        }


class DemoRetriever:
    """No-key keyword search over the records, with a deterministic templated answer."""

    def __init__(self, records: list[dict]):
        self.records = records
        self._docs = [
            {"rec": r, "tokens": _tokens(r["title"] + " " + r["text"]), "title_tokens": set(_tokens(r["title"]))}
            for r in records
        ]

    def search(self, question: str, k: int) -> list[dict]:
        q = _tokens(question)
        if not q:
            return []
        qset = set(q)
        scored = []
        for d in self._docs:
            if not d["tokens"]:
                continue
            tok = d["tokens"]
            overlap = sum(1 for t in tok if t in qset)
            if not overlap:
                continue
            title_hits = len(qset & d["title_tokens"])
            score = overlap + 3 * title_hits          # title matches weigh more
            scored.append((score, d["rec"]))
        scored.sort(key=lambda x: x[0], reverse=True)
        return [r for _, r in scored[:k]]

    @staticmethod
    def _describe(rec: dict) -> str:
        kind = rec.get("kind")
        t = rec["title"]
        if kind == "artwork":
            who = f" by {rec['artist']}" if rec.get("artist") else ""
            when = f" ({rec['date']})" if rec.get("date") else ""
            return f"“{t}”{who}{when} is in the {rec['locator']}."
        if kind == "gallery":
            return f"The {t} gallery is on {rec['locator']}."
        if kind == "exhibition":
            return f"“{t}” — {rec['locator']}."
        if kind in ("space", "wayfinding"):
            return f"{t}: {rec['locator']}."
        return f"{t} ({rec['locator']})."

    def answer(self, question: str, k: int) -> dict:
        hits = self.search(question, k)
        if not hits:
            msg = ("I couldn't find anything matching that in the collection records. "
                   "Try an artwork title, an artist, a gallery, or a place like “chapel” or “café.”")
        else:
            lead = self._describe(hits[0])
            extra = ""
            if len(hits) > 1:
                extra = f" You may also want {hits[1]['title']}."
            msg = f"{lead}{extra}"
        return {
            "answer": msg,
            "sources": hits,
            "mode": "demo",
        }


class GuideBackend:
    """Front door for the web app. Uses the real model when possible, demo otherwise."""

    def __init__(self, k: int = 6):
        self.k = k
        if not DEMO_DATA.exists():
            # First run on a fresh host (e.g. Streamlit Cloud) — derive it from the xlsx.
            import build_demo_data
            recs = build_demo_data.build()
            DEMO_DATA.parent.mkdir(parents=True, exist_ok=True)
            DEMO_DATA.write_text(json.dumps({"records": recs}, ensure_ascii=False), encoding="utf-8")
        self.records = json.loads(DEMO_DATA.read_text(encoding="utf-8"))["records"]
        self.enricher = EnrichmentIndex(self.records)
        self.demo = DemoRetriever(self.records)
        self.force_demo = os.environ.get("MUSEUM_GUIDE_DEMO") == "1"
        self._guide = None          # the real MuseumGuide, built lazily
        self._guide_error: Optional[str] = None

    # -- mode ------------------------------------------------------------- #

    @property
    def live_available(self) -> bool:
        return bool(os.environ.get("OPENAI_API_KEY")) and not self.force_demo

    def _get_guide(self):
        """Build the real MuseumGuide once; remember the error if it can't build."""
        if self._guide is not None or self._guide_error is not None:
            return self._guide
        try:
            from museum_guide import MuseumGuide
            self._guide = MuseumGuide(k=self.k).build()
        except Exception as exc:                       # pragma: no cover - env dependent
            self._guide_error = f"{type(exc).__name__}: {exc}"
            self._guide = None
        return self._guide

    def warmup(self) -> None:
        """Build the vector store at startup (slow) so the first request is fast."""
        if self.live_available:
            self._get_guide()

    def status(self) -> dict:
        return {
            "mode": "live" if (self.live_available and self._guide_error is None) else "demo",
            "live_available": self.live_available,
            "records": len(self.records),
            "guide_error": self._guide_error,
        }

    # -- answering -------------------------------------------------------- #

    def _attach(self, sources: list[dict]) -> list[dict]:
        """Merge enrichment onto a list of {title, locator} source dicts."""
        out = []
        for s in sources:
            merged = {"title": s.get("title", ""), "locator": s.get("locator", "")}
            # demo sources are already full records; live sources are title+locator only
            merged.update({k: s.get(k, "") for k in ("kind", "artist", "date", "image_url", "thumb_url")})
            enr = self.enricher.enrich(merged["title"], merged["locator"])
            for key, val in enr.items():
                if val and not merged.get(key):
                    merged[key] = val
            if merged.get("kind") == "artwork" and not merged.get("marble_url"):
                merged["marble_url"] = enr.get("marble_url", "")
            out.append(merged)
        return out

    def answer(self, question: str) -> dict:
        question = (question or "").strip()
        if not question:
            return {"answer": "Ask me about an artwork, artist, gallery, exhibition, or where to find something.",
                    "sources": [], "mode": self.status()["mode"]}

        if self.live_available:
            guide = self._get_guide()
            if guide is not None:
                payload = guide.answer(question)           # {question, answer, sources[{title,locator}]}
                return {
                    "answer": payload["answer"],
                    "sources": self._attach(payload["sources"]),
                    "mode": "live",
                }
            # real guide failed to build -> fall through to demo, surfaced in status()

        payload = self.demo.answer(question, self.k)
        payload["sources"] = self._attach(payload["sources"])
        return payload
