"""Export the checked-in evaluation workbooks to stable CSV/JSON artifacts."""
from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "tests" / "Museum_Guide_Question_Tests_RAG3.xlsx"
OUT = Path(__file__).resolve().parent
RESULTS = OUT / "results"


def rows_for(sheet) -> list[tuple[Any, ...]]:
    rows = []
    for row in sheet.iter_rows(values_only=True):
        question = row[0] if row else None
        if not question or str(question).strip().lower() in {"question", "summary", "total"}:
            continue
        rows.append(row)
    return rows


def write_csv(path: Path, fields: list[str], rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="ignore", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    if not SOURCE.is_file():
        raise FileNotFoundError(f"Evaluation source workbook not found: {SOURCE}")

    workbook = load_workbook(SOURCE, read_only=True, data_only=True)
    canonical = rows_for(workbook["RAG Tests 3"])
    test_ids: dict[str, str] = {}
    test_rows: list[dict[str, Any]] = []
    for index, row in enumerate(canonical, start=1):
        question, _, reference = row[:3]
        if question in test_ids:
            raise ValueError(f"Duplicate question in canonical test set: {question}")
        question_id = f"RAG3-{index:03d}"
        test_ids[question] = question_id
        test_rows.append({
            "question_id": question_id,
            "question": question,
            "reference_answer": reference,
        })

    write_csv(OUT / "test_set.csv", ["question_id", "question", "reference_answer"], test_rows)
    history: list[dict[str, Any]] = []
    hand_grades: list[dict[str, Any]] = []

    def export_simple(sheet_name: str, output_name: str, system_version: str,
                      hand_grader: str | None = None) -> list[dict[str, Any]]:
        exported = []
        for row in rows_for(workbook[sheet_name]):
            question, answer, reference = row[:3]
            if question not in test_ids:
                raise ValueError(f"{sheet_name} question is absent from canonical test set: {question}")
            correct = row[3] if len(row) > 3 else None
            result = {
                "question_id": test_ids[question],
                "question": question,
                "reference_answer": reference,
                "answer": answer,
                "worksheet_correct_flag": correct,
            }
            exported.append(result)
            if hand_grader and isinstance(correct, bool):
                hand_grades.append({
                    "question_id": test_ids[question],
                    "system_version": system_version,
                    "hand_grade_correct": correct,
                    "grader_as_reported": hand_grader,
                    "source_sheet": sheet_name,
                    "answer": answer,
                })
        write_csv(RESULTS / output_name,
                  ["question_id", "question", "reference_answer", "answer", "worksheet_correct_flag"],
                  exported)
        history.append({
            "system_version": system_version,
            "source_sheet": sheet_name,
            "questions": len(exported),
            "worksheet_correct_flags_true": sum(r["worksheet_correct_flag"] is True for r in exported),
            "hand_grade_provenance": "reported as hand-graded" if hand_grader else "not independently confirmed",
        })
        return exported

    baseline = export_simple("GPT 4o-mini", "baseline_gpt4o_mini_15.csv", "GPT-4o-mini baseline",
                             "Not named in Sprint Packet #1")
    export_simple("Initial RAG", "initial_rag_15.csv", "Initial RAG")

    v2_rows = []
    for row in rows_for(workbook["RAG Tests 2"]):
        question, answer, reference, worksheet_correct, judge_pass, correctness, completeness, groundedness, fluency = row[:9]
        if question not in test_ids:
            raise ValueError(f"RAG Tests 2 question is absent from canonical test set: {question}")
        item = {
            "question_id": test_ids[question],
            "question": question,
            "reference_answer": reference,
            "answer": answer,
            "worksheet_correct_flag": worksheet_correct,
            "llm_judge_pass": judge_pass,
            "correctness": correctness,
            "completeness": completeness,
            "groundedness": groundedness,
            "fluency": fluency,
        }
        v2_rows.append(item)
        if isinstance(worksheet_correct, bool):
            hand_grades.append({
                "question_id": test_ids[question],
                "system_version": "RAG v2",
                "hand_grade_correct": worksheet_correct,
                "grader_as_reported": "Jack Ownes (spelling in Sprint Packet #3)",
                "source_sheet": "RAG Tests 2",
                "answer": answer,
            })
    v3_rows = []
    for row in rows_for(workbook["RAG Tests 3"]):
        question, answer, reference, worksheet_correct, judge_pass, correctness, completeness, groundedness, fluency = row[:9]
        if question not in test_ids:
            raise ValueError(f"RAG Tests 3 question is absent from canonical test set: {question}")
        v3_rows.append({
            "question_id": test_ids[question],
            "question": question,
            "reference_answer": reference,
            "answer": answer,
            "worksheet_correct_flag": worksheet_correct,
            "llm_judge_pass": judge_pass,
            "correctness": correctness,
            "completeness": completeness,
            "groundedness": groundedness,
            "fluency": fluency,
        })

    scored_fields = [
        "question_id", "question", "reference_answer", "answer", "worksheet_correct_flag",
        "llm_judge_pass", "correctness", "completeness", "groundedness", "fluency",
    ]
    write_csv(RESULTS / "rag_v2_llm_judge_30.csv", scored_fields, v2_rows)
    write_csv(RESULTS / "rag_v3_llm_judge_50.csv", scored_fields, v3_rows)
    write_csv(
        RESULTS / "hand_grades.csv",
        ["question_id", "system_version", "hand_grade_correct", "grader_as_reported", "source_sheet", "answer"],
        hand_grades,
    )

    def scored_summary(version: str, rows: list[dict[str, Any]], hand_confirmed: bool) -> dict[str, Any]:
        correct_scores = [r["correctness"] for r in rows if isinstance(r["correctness"], (int, float))]
        passes = sum(r["llm_judge_pass"] is True for r in rows)
        return {
            "system_version": version,
            "questions": len(rows),
            "llm_judge_passes_correctness_at_least_4": passes,
            "mean_correctness": round(sum(correct_scores) / len(correct_scores), 2) if correct_scores else None,
            "worksheet_correct_flags_true": sum(r["worksheet_correct_flag"] is True for r in rows),
            "independent_hand_grades_confirmed": hand_confirmed,
        }

    history.extend([
        scored_summary("RAG v2", v2_rows, True),
        scored_summary("RAG v3", v3_rows, False),
    ])
    baseline_summary = {
        "system_version": "GPT-4o-mini baseline",
        "questions": len(baseline),
        "hand_correct": sum(r["worksheet_correct_flag"] is True for r in baseline),
        "hand_grade_source": "Sprint Packet #1 reports 3/15 manually graded",
        "same_set_as_rag_v2_or_v3": False,
    }
    summary = {
        "source_workbook": str(SOURCE.relative_to(ROOT)),
        "canonical_test_set_questions": len(test_rows),
        "question_ids": "Generated in workbook row order as RAG3-001 through RAG3-050; the source sheets have no question IDs.",
        "baseline": baseline_summary,
        "evaluations": history[1:],
        "comparison_caveat": "Historical baseline contains 15 questions; RAG v2 and v3 contain 30 and 50. No matched same-set baseline judge results were found.",
    }
    (RESULTS / "summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    workbook.close()
    print(f"Exported {len(test_rows)} test questions, {len(hand_grades)} hand grades, and historical result summaries.")


if __name__ == "__main__":
    main()
