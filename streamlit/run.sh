#!/usr/bin/env bash
# One-command local run (macOS / Linux). Double-click or: bash run.sh
# Opens the guide in your browser at http://localhost:8501
set -e
cd "$(dirname "$0")"
python3 -m pip install -r requirements.txt
# To get real AI answers instead of the demo, set your key first:
#   export OPENAI_API_KEY=sk-...
python3 -m streamlit run streamlit_app.py
