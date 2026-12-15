# experiments/ — on-demand vision (image-to-text)

An experiment that lets the guide **look at an artwork when a question needs it**, instead
of answering every visual question from text alone.

## Why

`museum_guide.py` is text-only. Colour/appearance questions fail unless someone has already
written a description into the sheet — which is the documented *Spring* (Goncharova) failure
case in `CLAUDE.md` (rule #6: *don't use unverified visual details*). Looking at the official
museum JPEG turns a colour answer from a **guess** into something **verified** from the image.

## What's here

| File | Purpose |
|------|---------|
| `vision_museum_guide.py` | `VisionMuseumGuide`, a subclass of the production `MuseumGuide`. Adds a router + a live vision path. Reuses the real module for everything else. |
| `Museum_Guide_Vision_Experiment.ipynb` | Colab notebook: clone → install → set key → build → ask a couple of questions. |

## How it decides to use vision (so it isn't run on every question)

A question goes to the **vision** path only when **both** are true:

1. the wording is about appearance (colour, depicted, looks like, background, wearing, …), and
2. the retrieved record actually has an image.

Otherwise it falls back to normal **text** RAG — no image, no extra cost. `guide.last_route`
("vision" / "text") tells you which ran, so you can count how often the paid step fires.

The keyword gate is tuned conservatively (it leaves out ambiguous words like "painted" so
*"who painted Spring?"* stays on the cheap text path). For higher recall on unusual phrasings,
build with `VisionMuseumGuide(use_llm_router=True)` — a cheap **text-only** yes/no classifier
(no image tokens).

## Model choice

Defaults to OpenAI vision (`VISION_MODEL`, default `gpt-4o-mini`) because this repo already
uses an OpenAI key and `code/add_image_captions.py` already uses that model — no new accounts,
no GPU. A Hugging Face model (BLIP-2 / LLaVA) is a reasonable no-per-call-cost alternative but
needs a Colab **GPU** runtime and is generally weaker at colour/VQA; swap `answer_visual()` if
you want to compare.

## Relationship to `code/add_image_captions.py`

That script does the same "looking" **in bulk, ahead of time**, writing descriptions into the
sheet. This does it **live, only when asked**. They coexist: if a row already has a description,
text RAG may answer with no vision call at all.

## Run

```bash
pip install -r ../requirements.txt openai
export OPENAI_API_KEY=sk-...
python vision_museum_guide.py "What colours are used in Spring?"
```

Or open the notebook in Colab (recommended — image URLs are reachable there).

## Caveats (per CLAUDE.md)

- Vision output is a model reading a JPEG; keep it to **what's visible** (the prompt enforces
  this) and cite the image. Don't present it as a curator's verified fact.
- This hasn't been run through `eval/` yet. To claim an improvement, add a few colour/appearance
  cases to the test set and compare text-only vs vision on the **same** questions.
