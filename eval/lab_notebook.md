# Museum Guide evaluation lab notebook

This log records iterations supported by the checked-in sprint packets, workbooks, notebooks, and repository history. Reported scores are labeled by their source; this audit did not rerun model evaluations. Historical runs are not directly comparable where the model, test-set size, or grading evidence differs.

## Baseline and initial RAG — November 2026

| System/round | Change and reason | Test and saved result | Decision / evidence |
|---|---|---|---|
| No-RAG baseline (Sprint Packet #1) | Direct GPT-4o-mini prompts in Google Colab; no retrieval. | 15 original questions; packet reports 3/15 hand-graded correct. Baseline responses and worksheet correctness flags are saved in the evaluation workbook and exported to `results/baseline_gpt4o_mini_15.csv`. | Kept as the baseline. The packet does not identify the grader or record a fully automated run command. |
| Initial RAG (Sprint Packet #2) | Added retrieval over collected museum records to address unsupported/incorrect general-model answers. | 15 questions; packet reports 20% for the system and baseline, while noting that the judge was not yet working. The workbook contains initial RAG answers and `Correct?` flags but no automatic judge rubric scores. | Kept as an early iteration. The packet's percentages cannot be treated as judge results. |

## RAG v2 — reported in Sprint Packet #3

The notebook changed the generator to `gpt-5.4-mini`, loaded six workbook tabs, set retrieval `k=6`, and added an anchored LLM judge. It evaluated the prior 15 questions plus 15 new questions. The saved workbook has 30 answers, judge pass/fail, and correctness/completeness/groundedness/fluency scores. The recorded result is **27/30 passes** at correctness ≥ 4/5, with mean correctness **4.63/5**. Packet #3 reports 30 hand grades by Jack Ownes (spelling in packet) and 30/30 agreement with the judge; the `Correct?` flags are preserved separately in `results/hand_grades.csv`.

The sprint packet describes targeted iterations for exhibition retrieval (reported 20%→50%), directory retrieval (50%→50%), dataset expansion (50%→50%), and changing the LLM/judge (50%→90%). Those figures are transcribed as team-reported iteration notes, not independently recomputed; the packet does not establish that every comparison used identical questions and grading conditions. The RAG v2 saved 27/30 judge result is the reproducible output currently available for that round.

## RAG v3 — saved notebook and workbook

The v3 notebook added 20 questions to the RAG v2 set and records a 50-question run. Its saved output reports **45/50 judge passes** at correctness ≥ 4/5 and mean correctness **4.64/5**. It uses the same stated models, retrieval setting, and rubric as v2. The workbook also contains `Correct?` flags, exported as worksheet values, but the sprint packet only confirms independent human grading for the 30-case v2 round; the extra 20 flags are not treated as verified hand grades here.

## Post-presentation change record

Sprint Packet #3 (November 23, 2026) says the team was preparing a presentation. Repository history shows later app/platform files added on December 6, 2026, including a Streamlit interface, a FastAPI interface, and static web/widget assets. These are documented as post-sprint repository changes; the available repository does not contain the referenced Final Report PDF or a presentation date, so it cannot establish whether the additions were post-presentation. No evaluation score is attributed to these interface changes. The team should confirm the presentation date and whether this work followed it before treating this entry as a post-presentation history.

## Audit follow-up and unresolved evidence

- `eval/export_results.py` now exports the test set, historical outputs, rubric scores, and separately attributed hand grades from the existing workbook.
- `eval/run_baseline.py` can run the no-RAG GPT-4o-mini baseline on the canonical 50-question set; no such rerun was performed during this audit because it needs an OpenAI API key and makes paid API calls.
- The historical baseline covers only 15 questions and has no saved baseline judge scores. The RAG rounds cover 30 and 50 questions, so the figures do not establish a matched baseline improvement.
- `eval/safety_cases.csv` adds privacy and uncertainty cases for future testing. They have not been run or scored.
- The attached Final Report PDF mentioned in the task was not present in the repository/session files available for this audit. No claims from it have been inferred.
