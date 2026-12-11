# Raclin Murphy Museum Guide

A retrieval-augmented question-answering project for the [Raclin Murphy Museum of Art](https://raclinmurphymuseum.nd.edu/) at the University of Notre Dame. It uses museum collection, exhibition, gallery, and wayfinding records to answer visitor questions with source citations. The repository includes a lightweight demo, an OpenAI-backed live mode, research/evaluation notebooks, and saved historical evaluation artifacts.

## What is in this repository

| Path | Purpose |
|---|---|
| `streamlit/` | Visitor-facing Streamlit app, FastAPI alternative, static web widget, and the dataset copy used by these apps. |
| `museum_guide.py` | Root-level importable RAG module and CLI; uses the root dataset by default. |
| `code/museum_guide.py` | Research RAG module; uses `data/Raclin_Murphy_Museum_Galleries_Dataset.xlsx` by default. |
| `code/Museum_Guide_RAG_v2_with_judge.ipynb` | Recorded 30-question RAG v2 run with an anchored LLM judge. |
| `code/Museum_Guide_RAG_v3_with_judge.ipynb` | Recorded 50-question RAG v3 run with the same judge rubric. |
| `code/Museum_Guide_RAG_Starter (1).ipynb` | Earlier RAG implementation, retained as historical reference. |
| `data/` | Museum reference files and the current research dataset. |
| `tests/` | Evaluation workbooks, test notebooks, and failure analysis. |
| `eval/` | CSV exports, evaluation instructions, safety cases, and the lab notebook. |
| `Sprint Packets/` | Team sprint records (Packets 1–3). |

The research and app directories contain copies of the RAG module and dataset. Use the module and data file described for the chosen workflow; do not assume these copies are automatically synchronized.

## Try the visitor app locally

Python 3.10 or newer is recommended. From the repository root:

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
python -m pip install -r streamlit/requirements.txt
python streamlit/build_demo_data.py
streamlit run streamlit/streamlit_app.py
```

Open the local URL printed by Streamlit. Without an API key the app runs in **Demo** mode: it uses keyword matching over the records, not the RAG/LLM, and is not an accuracy evaluation. To enable **Live** answers, set `OPENAI_API_KEY` in the environment or the deployment's secret store before starting the app. Live mode sends visitor questions to OpenAI for embeddings and answer generation and may incur API charges. Never commit the key.

The FastAPI app is an alternative UI. Install the same requirements, then run:

```bash
cd streamlit
uvicorn app:app --host 127.0.0.1 --port 8000
```

Open `http://127.0.0.1:8000`. The FastAPI app also uses demo mode when no key is present. For public deployment, configure `MUSEUM_ALLOW_ORIGINS` to the required site origins rather than leaving the default wildcard, and review hosting, visitor notice/consent, and third-party data handling first. The code does not persist chat transcripts to an application database; hosting and model-provider logging/retention are governed by those services and their settings.

## Run the standalone RAG module

Install the research dependencies from the repository root:

```bash
python -m pip install -r requirements.txt
export OPENAI_API_KEY="..."       # Windows PowerShell: $env:OPENAI_API_KEY="..."
python museum_guide.py "Where is the chapel?"
```

The root module loads `Raclin_Murphy_Museum_Galleries_Dataset.xlsx` from the repository root by default. Set `MUSEUM_DATASET` to another workbook path when needed. The research copy can be run with `python code/museum_guide.py "Where is the chapel?"`; it defaults to the workbook under `data/`. Both live workflows use `gpt-5.4-mini`, `text-embedding-3-small`, and `k=6` unless changed in code. Building embeddings and generating answers require an OpenAI API key and send the relevant records/question to OpenAI.

## Reproduce and inspect evaluations

### Export the saved evaluation evidence

The evaluation workbooks are the source for the committed historical outputs. With `openpyxl` installed (included in the root requirements):

```bash
python eval/export_results.py
```

This regenerates `eval/test_set.csv`, historical baseline and RAG result CSVs, a separate `eval/results/hand_grades.csv`, and `eval/results/summary.json` from `tests/Museum_Guide_Question_Tests_RAG3.xlsx`. It does not call an LLM or change the source workbooks.

### Re-run a baseline on the full current test set

The historical GPT-4o-mini baseline was run without retrieval in Colab on 15 questions. To run that same no-RAG baseline on the current 50-question test set (requires root dependencies and a working OpenAI API key):

```bash
python eval/run_baseline.py
```

It writes a fresh response file to `eval/results/baseline_gpt4o_mini_rerun.csv`. This run is not part of the saved historical scores until its outputs are independently graded and recorded. The research notebooks, rather than a local one-command harness, contain the saved RAG generation and judge procedure:

1. Open the v3 notebook in Google Colab and provide `OPENAI_API_KEY` through Colab Secrets.
2. Upload `data/Raclin_Murphy_Museum_Galleries_Dataset.xlsx` when prompted, then run all cells.
3. The notebook runs the guide and judge for 50 questions. Re-running it makes live API calls; save the resulting CSV and retain the generated responses and rubric grades. The existing workbook results are historical records, not a result of running the notebook during this audit.

See [`eval/README.md`](eval/README.md) for field definitions, data provenance, and interpretation notes. See [`eval/lab_notebook.md`](eval/lab_notebook.md) for documented iterations and unresolved post-presentation provenance.

## What the saved scores do and do not show

- The original GPT-4o-mini, no-RAG baseline has 15 saved answers and hand grades; Sprint Packet #1 reports **3/15 correct**.
- The saved RAG v2 sheet has **27/30** LLM-judge passes (correctness ≥ 4/5), mean correctness **4.63/5**. Sprint Packet #3 reports 30 hand grades and 30/30 judge agreement.
- The saved RAG v3 sheet has **45/50** LLM-judge passes and mean correctness **4.64/5**. Its `Correct?` worksheet flags are preserved in the export, but the sprint materials do not confirm independent hand review for all 50.
- These are not a controlled baseline comparison: the baseline was run on 15 cases, while the RAG rounds used 30 and 50; no saved same-set baseline judge scores were found. Do not interpret them as a measured improvement over a matched baseline. The sprint packet's reported 20% baseline auto-judge score is not accompanied by a saved baseline judge-results column/file.
- The baseline/no-RAG, RAG v2, and RAG v3 outputs, source workbook, and stated grading rubric are preserved in the repository. The audit did not rerun paid model evaluations.

`eval/safety_cases.csv` contains privacy and uncertainty test cases that are not included in the historical 50-question score. They are pending execution and must not be counted as passed.

## Replicate or fork

To create an independent copy, fork this GitHub repository (or clone it) and keep the code, dataset, test workbook, and evaluation exports together. Follow the local app or notebook instructions above. Supply your own OpenAI API key through an environment variable or the platform's secret manager; do not put it in a notebook, source file, or commit. Before publishing a fork or deploying for visitors, review dataset source/attribution, update time-sensitive exhibition/wayfinding records, disclose third-party processing, configure origins, and rerun the documented tests. Do not present historical results as measurements of a changed fork.

## Team

- Jack Owens
- Passion Hood
- Luke Collins
