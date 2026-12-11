# Evaluation artifacts

## Source and regeneration

`test_set.csv` and the files under `results/` are deterministic exports from `tests/Museum_Guide_Question_Tests_RAG3.xlsx`. Regenerate them from the repository root with:

```bash
python eval/export_results.py
```

The exporter requires `openpyxl` (available via `python -m pip install -r requirements.txt`). It makes no API calls and does not modify the source workbook. Question IDs (`RAG3-001` … `RAG3-050`) are generated from the RAG3 sheet order because the workbook did not contain IDs. The source question wording, references, answers, and score values are retained.

## Files and grade provenance

- `test_set.csv`: canonical 50-question RAG v3 set and reference answers.
- `results/baseline_gpt4o_mini_15.csv`: 15 historical no-RAG GPT-4o-mini answers and worksheet correctness flags.
- `results/initial_rag_15.csv`: 15 historical initial-RAG answers and worksheet flags.
- `results/rag_v2_llm_judge_30.csv`: 30 RAG v2 answers, worksheet correctness flags, judge pass/fail, and four anchored scores.
- `results/rag_v3_llm_judge_50.csv`: 50 RAG v3 answers and judge scores. Its worksheet correctness flags are retained as recorded but are not labeled hand grades because the sprint documents do not confirm independent human review for all 50.
- `results/hand_grades.csv`: a separate file for the baseline's 15 manually graded outputs and RAG v2's 30 reported hand grades. It keeps human grades separate from automatic judge scores. Sprint Packet #1 does not identify the baseline grader; Sprint Packet #3 spells the RAG v2 grader as “Jack Ownes.”
- `results/summary.json`: counts, mean correctness, and comparison caveats derived from the workbook.
- `../eval/safety_cases.csv`: additional privacy/uncertainty cases. These are new, unrun cases and are not part of any reported score.

`worksheet_correct_flag` means only that the workbook's `Correct?` value has been preserved. It is called a hand grade in `hand_grades.csv` only where sprint documentation supports that attribution.

## Historical evaluation method

The baseline was a direct GPT-4o-mini answer without retrieval, run from Google Colab on the original 15 questions. Sprint Packet #1 reports 3/15 manually correct. `python eval/run_baseline.py` reproduces the no-RAG call pattern against all 50 canonical questions and writes a new response file; it requires `OPENAI_API_KEY`, uses `gpt-4o-mini` at temperature 0, and does not grade the answers.

The RAG v2 and v3 notebooks use `gpt-5.4-mini` for generation and judging, `text-embedding-3-small` embeddings, retrieval `k=6`, and an anchored 1–5 rubric for correctness, completeness, groundedness, and fluency. A correctness score of 4 or 5 is a pass. Open the relevant notebook in Colab, set `OPENAI_API_KEY` using Colab Secrets, upload the required dataset when prompted, and run all cells. This makes paid API calls. The notebooks' recorded outputs and the workbooks are historical evidence; they were not rerun during this audit.

## Interpretation limits

The saved baseline has 15 cases, RAG v2 has 30, and RAG v3 has 50. The repository does not contain baseline answers and judge grades for the canonical 50 questions, so the historical results are not a same-test-set comparison. The v3 workbook includes 50 `Correct?` flags, but Packet #3 only confirms hand grading of the 30-question RAG v2 round. The reported Packet #3 baseline auto-judge score has no corresponding saved baseline judge-results file/column. Treat those gaps as unverified, not as evidence of equal scoring or accuracy improvement.
