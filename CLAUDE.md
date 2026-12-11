# CLAUDE.md — Raclin Murphy Museum Guide

## Project overview

This repository contains a Retrieval-Augmented Generation (RAG) museum guide chatbot for the **Raclin Murphy Museum of Art at the University of Notre Dame**. The guide is intended to answer visitor questions about the museum's collection, exhibitions, and finding locations inside the museum.

The goal is to provide **accurate, clear, useful, and source-grounded** answers. If the available museum materials do not support an answer, say what cannot be verified rather than guessing.

## Current system and repository map

- `streamlit/streamlit_app.py` is the visitor-facing Streamlit app. It uses `streamlit/guide_backend.py` and the copied `streamlit/museum_guide.py`. With no OpenAI key it provides a keyword-match demo; with a key it builds a Chroma index and uses OpenAI embeddings and chat. `streamlit/app.py` is the alternative FastAPI UI.
- `museum_guide.py` is the root-level importable RAG module/CLI and uses the root-level dataset by default.
- `code/museum_guide.py` is the research module/CLI and defaults to `data/Raclin_Murphy_Museum_Galleries_Dataset.xlsx`.
- `code/Museum_Guide_RAG_v2_with_judge.ipynb` and `code/Museum_Guide_RAG_v3_with_judge.ipynb` hold the research and LLM-judge workflows. The v3 notebook evaluates 50 questions; v2 evaluates 30.
- `data/` contains the research dataset and museum reference files. App and root copies of the dataset are separate files; do not assume edits propagate.
- `tests/` contains question/evaluation workbooks and failure analysis. `eval/` contains generated CSV exports, the test set, safety cases, and the lab notebook. `Sprint Packets/` contains the three team reports.
- Root `requirements.txt` is for the standalone RAG module/evaluation utilities; `streamlit/requirements.txt` is for the web app.

The README documents install and run commands, API-key requirements, evaluation export/re-run steps, results caveats, and fork guidance. Verify commands against the current files before changing them.

## Evaluation status and limitations

- Historical baseline: GPT-4o-mini without RAG, run in Colab on 15 questions; Sprint Packet #1 reports 3/15 hand-graded correct.
- Historical RAG v2: 27/30 LLM-judge passes (correctness ≥ 4/5), mean correctness 4.63/5. Sprint Packet #3 reports 30 hand grades and 30/30 agreement with the judge.
- Historical RAG v3: 45/50 LLM-judge passes, mean correctness 4.64/5. The v3 workbook includes a `Correct?` field, but available sprint materials do not establish that all 50 received independent hand review.
- The baseline was not evaluated on the same saved 30- or 50-question set with the same saved judge output. These historical figures are not a controlled, matched comparison. Sprint Packet #3 reports a 20% baseline auto-judge score, but no matching baseline judge-result file/column was found.
- `python eval/export_results.py` exports the committed workbook evidence without API calls. `python eval/run_baseline.py` reruns the no-RAG GPT-4o-mini baseline across the canonical 50-question set and requires an OpenAI key. RAG generation/judging remains in the Colab notebooks and requires an OpenAI key.
- `eval/safety_cases.csv` holds unrun privacy/uncertainty cases. Do not report them as passing.

Do not claim that an improvement was implemented or accuracy improved unless code changes and comparable before/after evaluation support the claim. Historical spreadsheet and notebook outputs are evidence of recorded runs, not independent reproduction.

## Source and answer rules

1. Prefer official Raclin Murphy Museum information and other sources explicitly vetted by the team.
2. Ground factual claims in retrieved information. Do not invent artist names, artwork attributes, gallery locations, exhibition details, donors, or dates.
3. Distinguish a missing record from a confirmed negative answer. If a record lacks information, say that the available records do not establish the answer.
4. Treat temporary exhibitions and navigation information as potentially time-sensitive. Check available dates and location information rather than assuming they remain current.
5. Keep answers understandable to visitors without specialized art or technical knowledge.
6. Do not use unverified visual details to describe artwork colors or other image-dependent features.
7. If a visitor request goes beyond the museum records or the guide's capabilities, state the limitation and suggest a reasonable way to verify the information.

## Visitor privacy and responsible use

The team established these rules in Sprint Packet #2:

- Do not collect personal visitor information without clear consent.
- Do not permanently store visitor conversations without consent.
- Do not present unverified artwork information as fact.
- Do not require personal visitor information to give general exhibit suggestions; use voluntarily shared interests for personalization.
- Do not share visitor data with third parties without appropriate notice, authorization, and consent.

These are **project requirements**; do not assume every rule is already enforced in code. Include appropriate negative and decline-or-flag test cases.

## Evaluation guidelines

- Use the project's existing test questions and evaluation files. Avoid silently changing their identifiers or scoring rubric.
- Evaluate the baseline and updated guide on the **same test set** and **same grading criteria** for a fair comparison.
- Maintain tests for ordinary collection questions, exhibit details, wayfinding, ambiguous questions, unverified information, and privacy-related requests.
- Preserve generated responses and evaluation evidence in version-controlled results files where practical, without committing sensitive data.
- Keep human grades separate from automatic judge grades until the independent human review is complete.
- Document failures with the question, response, expected behavior, likely cause (clearly labeled if unverified), and a proposed correction.
- For each iteration, note what changed, why it changed, the test set used, scores before and after, and whether the change was kept.

## Known failure cases from Sprint Packet #3

### Artwork color description

For *Spring* by Natalia Goncharova, the guide could not verify artwork colors from the available written collection record. Investigate whether verified visual descriptions exist. Do not fabricate colors.

### Caption or credit-line retrieval

A question about the Bernard and Mary T. Norling Endowment for 18th- and 19th-Century Sculpture was not answered because the relevant caption or credit-line information was not retrieved. Check whether important captions and credit lines were omitted from the available dataset.

### Exhibition question interpretation

For *Mimmo Paladino: Present into Past*, the guide gave an incomplete response to a question about the exhibition. Test alternative phrasings and inspect whether the retrieved source actually contains the requested information.

## Guidance for contributors and AI coding assistants

- Read `README.md`, relevant code, and existing tests before making edits.
- Make small, reviewable changes and describe each change in the commit message or pull request.
- Do not replace existing datasets or test files without checking for current team changes.
- Do not invent measured results, source citations, model settings, or successful tests.
- Never commit API keys, credentials, private visitor information, or restricted material. Use environment variables and `.gitignore` for secrets.
- Preserve source attribution where feasible and respect data access and copyright restrictions.
- Ask for team review when changing the core RAG implementation, evaluation rubric, or source collection process.

## Visitor privacy and third-party processing

The live guide sends questions to OpenAI for embeddings and response generation. The app code does not save conversations in an application database, but hosting and model-provider retention/logging are outside that guarantee. Do not deploy it for visitors without suitable notice, consent, and review of provider/hosting terms. The Streamlit frontend retains chat messages in session state for the active session. Do not collect visitor personal information or share it without appropriate authorization and consent. The repository's privacy cases are not evidence that these protections are enforced; add and run tests before claiming enforcement.

## Contributor guidance

- Read `README.md`, relevant code, and existing tests before edits.
- Keep museum facts grounded in existing vetted records. Do not add or alter collection, exhibition, attribution, or wayfinding facts without source verification.
- Use the existing test questions and rubric. Preserve their order/content and distinguish hand grades from LLM-judge results.
- Do not infer missing data as a confirmed negative. Exhibition dates and wayfinding may become stale.
- Never commit API keys, visitor data, or restricted material. Keep secrets in environment variables or provider secret stores.
- Do not claim a result was rerun unless it was. Document the question set, model, rubric, outputs, and material limitations for each evaluation.
- Ask for team review before changing the core RAG pipeline, evaluation rubric, or source collection process.
