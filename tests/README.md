# Test and evaluation files

- `Museum_Guide_Question_Tests_RAG2.xlsx` preserves the original GPT-4o-mini baseline, initial-RAG answers, and the 30-question RAG v2 evaluation.
- `Museum_Guide_Question_Tests_RAG3.xlsx` preserves those sheets plus the 50-question RAG v3 results.
- `Museum_Guide_RAG_Starter (1).ipynb` and `Tests.ipynb` are earlier research/evaluation notebooks.
- `failure_analysis.md` records three reported failure cases and proposed follow-up tests.

The canonical 50-question set and machine-readable exports are in [`../eval/`](../eval/). Run `python eval/export_results.py` from the repository root to regenerate them from the RAG3 workbook. The original workbook is retained as the source. Historical outputs are not a matched baseline comparison: only 15 baseline answers are saved, while the RAG v2/v3 sheets contain 30/50 questions. See [`../eval/README.md`](../eval/README.md) for score provenance and human-grade limitations.