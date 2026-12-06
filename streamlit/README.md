# Raclin Murphy Museum — Gallery Guide platform

A small web platform that puts your RAG model (`museum_guide.py`) in front of
visitors: a mobile-first chat page they can open by scanning a QR code, **and** a
drop-in chat widget for the museum's own website. Answers come only from the
collection records, and every answer shows its sources — with artwork thumbnails
and "View on Marble" links where the dataset has them.

<p align="center">FastAPI backend · vanilla HTML/CSS/JS frontend · no build step</p>

---

## What's in the box

| File | What it is |
|------|------------|
| `museum_guide.py` | **Your model, unchanged.** The RAG pipeline (retrieval + LLM). |
| `Raclin_Murphy_Museum_Galleries_Dataset.xlsx` | **Your dataset.** The single source of truth. |
| `app.py` | FastAPI web server: serves the UI and the `/api/ask` endpoint. |
| `guide_backend.py` | Wraps the model: source enrichment + the no-key demo fallback. |
| `build_demo_data.py` | Turns the spreadsheet into `static/demo_data.json` (enrichment + demo). |
| `static/index.html`, `styles.css`, `app.js` | The visitor chat interface. |
| `static/embed.js` | The one-line floating widget for the museum website. |
| `static/embed-demo.html` | A sample host page showing that widget in place. |
| `static/demo_data.json` | Generated. Compact records with thumbnails/links. |
| `streamlit_app.py` | **Easiest way to get a public link.** Same engine, Streamlit UI. |
| `run.sh` / `run.bat` | One-command local run (Mac/Linux · Windows). |
| `requirements.txt`, `.env.example`, `Dockerfile` | Install / configure / deploy. |

**You already had the two files that matter most** — the model and the dataset.
Nothing else needs to be supplied; `build_demo_data.py` derives everything else
from the spreadsheet. (If your Colab notebook produced a `requirements.txt` or a
`floor_plan_model.json`, you don't need them here — the guide reads the `.xlsx`.)

---

## Getting it online — making it a link

There are two kinds of "link", and it's worth knowing which you want.

- **A demo link you can share today** — no setup. The preview already runs the
  interface in demo mode (keyword matches, no AI, no cost). Good for showing
  people the look and feel.
- **A link with real AI answers** — this has to run Python + your OpenAI key on a
  server. The three routes below go from easiest to most control.

### Option 1 — Streamlit Community Cloud (easiest, free, real answers)

The least painful way to a public `https://<your-app>.streamlit.app` link. ~10 minutes.

1. Put this folder in a **GitHub repo** (drag the files into a new repo on github.com, or `git push`).
2. Go to **share.streamlit.io** and sign in with GitHub.
3. **New app** → pick your repo → set the main file to **`streamlit_app.py`** → Deploy.
4. In the app's **Settings → Secrets**, paste one line:
   ```toml
   OPENAI_API_KEY = "sk-your-key-here"
   ```
   (Leave Secrets empty and it still runs — in demo mode.)

That's it — you get a shareable URL. Put a QR code to it on gallery signage.
The four steps that touch your accounts (GitHub, the key) are yours to do; I can't
do those from here.

### Option 2 — Run it on your own computer (just to try it)

macOS/Linux: double-click **`run.sh`** (or `bash run.sh`). Windows: double-click **`run.bat`**.
It installs what's needed and opens the guide at <http://localhost:8501>.
This link only works on **your** computer — it's for trying it, not sharing.

### Option 3 — The branded FastAPI app (most control)

The custom-designed UI (navy/gold, embeddable widget) deploys via the included
`Dockerfile` to Render, Railway, Fly.io, Hugging Face Spaces, or a campus server.
See **Deploy** below. Use this when you want the polished visitor UI and the
website embed; use Streamlit when you just want a link fast.

---

## Quick start

```bash
pip install -r requirements.txt
python build_demo_data.py          # once, and whenever the dataset changes

# Option A — DEMO mode (no key, no cost): great for trying the interface
uvicorn app:app --reload --port 8000

# Option B — LIVE mode (the real AI guide)
export OPENAI_API_KEY=sk-...        # Windows: set OPENAI_API_KEY=...
uvicorn app:app --port 8000
```

Open <http://localhost:8000>. The badge in the header reads **Live** or **Demo**
so you always know which is answering.

- **Demo mode** answers with keyword matches over the dataset — no embeddings, no
  LLM, no API cost. The whole UI (chat, source cards, thumbnails, the embed
  widget) works. It's for previewing and for graceful degradation, not for
  visitors.
- **Live mode** builds the Chroma vector store at startup (a few seconds) and then
  answers each question with `museum_guide.py`.

---

## Put it in front of visitors

### QR code in the galleries
Deploy the app (below), then generate a QR code pointing at its URL and print it
on gallery labels or entrance signage. Visitors scan it and the chat opens on
their phone — no app to install.

### Embed on the museum website
Add one line to the site template:

```html
<script src="https://YOUR-GUIDE-HOST/embed.js"
        data-src="https://YOUR-GUIDE-HOST"
        data-label="Ask the Gallery Guide"></script>
```

A gold-and-navy button floats in the corner; tapping it opens the guide in a
panel. It lives in a Shadow DOM, so it can't collide with the site's styles. See
it running at `/embed-demo` on the server.

---

## Deploy

**Docker (any host):**
```bash
docker build -t rmma-guide .
docker run -p 8000:8000 -e OPENAI_API_KEY=sk-... rmma-guide
```

**Anything that runs Python** (Render, Railway, Fly.io, a campus VM):
run `uvicorn app:app --host 0.0.0.0 --port $PORT` with `OPENAI_API_KEY` set.
Put it behind HTTPS and set `MUSEUM_ALLOW_ORIGINS` to the museum's domain.

For steady traffic, run a couple of workers behind the proxy, e.g.
`uvicorn app:app --workers 2`. Each worker builds its own vector store at
startup; for larger scale, point `MuseumGuide(persist_directory=...)` at a shared
Chroma directory so the embeddings are built once.

---

## Configuration

All optional except the key. See `.env.example`.

| Variable | Effect |
|----------|--------|
| `OPENAI_API_KEY` | Enables live answers. Absent → demo mode. |
| `MUSEUM_DATASET` | Path to the `.xlsx` (defaults to the one beside the code). |
| `MUSEUM_GUIDE_DEMO=1` | Force demo mode even with a key set. |
| `MUSEUM_ALLOW_ORIGINS` | Comma-separated allowed origins for CORS/embedding. |

---

## How it fits together

```
 visitor ─▶ index.html / embed.js        (the interface)
              │  POST /api/ask
              ▼
            app.py (FastAPI)              (the web layer)
              │
              ▼
         guide_backend.py                 (enrichment + mode switch)
          ├─ live:  museum_guide.py  ──▶  OpenAI (embeddings + chat)
          └─ demo:  keyword search over demo_data.json
                        ▲
         build_demo_data.py ── reads ──  Raclin_Murphy_Museum_Galleries_Dataset.xlsx
```

`guide_backend.py` is the only new moving part worth knowing: it takes the
`(title, locator)` citations the model returns and looks each one up in the
dataset to attach a thumbnail, a Marble link, and the artist/date — which is what
turns a plain citation into the source cards you see under each answer.

---

## Notes & limits

- **The model is untouched.** `museum_guide.py` is used exactly as you wrote it;
  all platform logic lives in `app.py` / `guide_backend.py`.
- **Enrichment matches on title** (disambiguated by locator). A handful of
  identically-titled works (e.g. several "Untitled") may occasionally attach the
  wrong thumbnail; everything still answers correctly, since the model's own
  citation text is authoritative.
- **Demo answers are intentionally plain** and labelled, so they're never mistaken
  for the real guide.
- Regenerate `static/demo_data.json` with `python build_demo_data.py` after any
  change to the spreadsheet (the Docker build does this automatically).
