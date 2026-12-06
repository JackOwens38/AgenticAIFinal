"""
build_demo_data.py
==================
Turn the museum workbook into one compact JSON file (``static/demo_data.json``)
used for two things:

  1. **Source enrichment** — the live backend looks up each citation the model
     returns (by title) and attaches its thumbnail / Marble link / page URL.
  2. **Demo mode** — when no OPENAI_API_KEY is present, a lightweight keyword
     retriever searches these records so the whole UI works with no API cost.

The sheet/column mapping deliberately mirrors ``SHEETS`` in ``museum_guide.py``
so the titles and locators here line up with what the real model cites.

Run it whenever the dataset changes:

    python build_demo_data.py
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
SPREADSHEET = HERE / "Raclin_Murphy_Museum_Galleries_Dataset.xlsx"
OUT = HERE / "static" / "demo_data.json"

# One entry per sheet: which column is the title, which make up the locator,
# and which optional columns carry display extras (image, link, artist, ...).
SHEETS = [
    {
        "sheet": "Artworks", "header": 3, "kind": "artwork",
        "title_col": "Title", "locator_cols": ["Gallery (assigned)", "Accession No."],
        "artist_col": "Artist / Creator", "date_col": "Date",
        "image_col": "Primary Image (JPEG URL)", "url_col": "Marble URL",
    },
    {
        "sheet": "Galleries", "header": 3, "kind": "gallery",
        "title_col": "Gallery", "locator_cols": ["Level"],
        "url_col": "Gallery Page URL",
    },
    {
        "sheet": "Exhibitions", "header": 3, "kind": "exhibition",
        "title_col": "Title", "locator_cols": ["Status", "Open", "Close"],
        "url_col": "URL",
    },
    {
        "sheet": "Floor Plan Directory", "header": 3, "kind": "space",
        "title_col": "Space", "locator_cols": ["Floor", "Position on floor"],
    },
    {
        "sheet": "Wayfinding", "header": 3, "kind": "wayfinding",
        "title_col": "Subject", "locator_cols": ["Type"],
    },
    {
        "sheet": "Themes (Marble portfolios)", "header": 3, "kind": "theme",
        "title_col": "Theme / Sub-collection", "locator_cols": ["Gallery"],
    },
]


def _clean(v) -> str:
    if v is None or (isinstance(v, float) and pd.isna(v)):
        return ""
    s = str(v).strip()
    return "" if s.lower() == "nan" else s


def _thumb(image_url: str) -> str:
    """Ask the Notre Dame IIIF server for a ~500px-wide copy instead of full size."""
    if not image_url:
        return ""
    # .../full/full/0/default.jpg  ->  .../full/500,/0/default.jpg
    return re.sub(r"/full/full/0/", "/full/500,/0/", image_url)


def _row_text(row, cols) -> str:
    """Every non-empty 'Column: value' line — the searchable passage for a record."""
    return "  ".join(
        f"{c}: {_clean(row[c])}"
        for c in cols
        if c != "#" and _clean(row[c])
    )


def build() -> list[dict]:
    records: list[dict] = []
    for spec in SHEETS:
        df = pd.read_excel(SPREADSHEET, sheet_name=spec["sheet"], header=spec["header"]).dropna(how="all")
        cols = list(df.columns)
        for _, row in df.iterrows():
            title = _clean(row.get(spec["title_col"], ""))
            if not title:
                continue
            locator = ", ".join(
                _clean(row[c]) for c in spec["locator_cols"]
                if c in df.columns and _clean(row[c])
            ) or spec["sheet"]
            image_url = _clean(row.get(spec.get("image_col", ""), "")) if spec.get("image_col") else ""
            rec = {
                "kind": spec["kind"],
                "title": title,
                "locator": locator,
                "text": _row_text(row, cols),
                "artist": _clean(row.get(spec.get("artist_col", ""), "")) if spec.get("artist_col") else "",
                "date": _clean(row.get(spec.get("date_col", ""), "")) if spec.get("date_col") else "",
                "image_url": image_url,
                "thumb_url": _thumb(image_url),
                "url": _clean(row.get(spec.get("url_col", ""), "")) if spec.get("url_col") else "",
            }
            records.append(rec)
    return records


if __name__ == "__main__":
    records = build()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({"records": records}, ensure_ascii=False), encoding="utf-8")
    kinds = {}
    for r in records:
        kinds[r["kind"]] = kinds.get(r["kind"], 0) + 1
    imgs = sum(1 for r in records if r["image_url"])
    print(f"Wrote {len(records):,} records -> {OUT.relative_to(HERE)}")
    print("  by kind:", ", ".join(f"{k}={v}" for k, v in kinds.items()))
    print(f"  with images: {imgs}")
    print(f"  size: {OUT.stat().st_size/1024:.0f} KB")
