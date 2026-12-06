"""
app.py
======
Web server for the Raclin Murphy Museum gallery guide.

It wraps the RAG model (via ``guide_backend.GuideBackend``) in a small FastAPI
app that serves:

  * ``GET  /``            the mobile-first visitor chat page
  * ``POST /api/ask``     {"question": "..."} -> {"answer", "sources", "mode"}
  * ``GET  /api/health``  readiness + whether it's running live or in demo mode
  * ``GET  /embed.js``    a drop-in script that floats the guide on any website
  * ``GET  /embed-demo``  a sample host page showing that floating widget

Run it:

    pip install -r requirements.txt
    export OPENAI_API_KEY=sk-...        # omit to run in no-cost demo mode
    uvicorn app:app --host 0.0.0.0 --port 8000

CORS is open by default so the embed widget works from the museum's own domain;
lock it down with MUSEUM_ALLOW_ORIGINS in production (comma-separated origins).
"""
from __future__ import annotations

import os
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from guide_backend import GuideBackend

HERE = Path(__file__).resolve().parent
STATIC = HERE / "static"

app = FastAPI(title="Raclin Murphy Museum Guide", docs_url=None, redoc_url=None)

_origins = os.environ.get("MUSEUM_ALLOW_ORIGINS", "*")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"] if _origins.strip() == "*" else [o.strip() for o in _origins.split(",") if o.strip()],
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

backend = GuideBackend()


@app.on_event("startup")
def _startup() -> None:
    # Build the vector store now (slow) so the first visitor question is fast.
    backend.warmup()


class AskRequest(BaseModel):
    question: str


@app.post("/api/ask")
def ask(req: AskRequest) -> JSONResponse:
    return JSONResponse(backend.answer(req.question))


@app.get("/api/health")
def health() -> JSONResponse:
    return JSONResponse({"status": "ok", **backend.status()})


@app.get("/embed.js")
def embed_js() -> FileResponse:
    return FileResponse(STATIC / "embed.js", media_type="application/javascript")


@app.get("/embed-demo")
def embed_demo() -> FileResponse:
    return FileResponse(STATIC / "embed-demo.html", media_type="text/html")


@app.get("/")
def index() -> FileResponse:
    return FileResponse(STATIC / "index.html", media_type="text/html")


@app.get("/healthz", response_class=PlainTextResponse)
def healthz() -> str:
    return "ok"


# Serve css / js / demo_data.json. Mounted last so it doesn't shadow the routes.
app.mount("/static", StaticFiles(directory=STATIC), name="static")
