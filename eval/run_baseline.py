"""Re-run the no-RAG GPT-4o-mini baseline on the canonical test set."""
from __future__ import annotations

import csv
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEST_SET = Path(__file__).resolve().parent / "test_set.csv"
OUTPUT = Path(__file__).resolve().parent / "results" / "baseline_gpt4o_mini_rerun.csv"


def main() -> None:
    if not os.environ.get("OPENAI_API_KEY"):
        raise RuntimeError("Set OPENAI_API_KEY before running the baseline.")
    if not TEST_SET.is_file():
        raise FileNotFoundError(f"Test set not found: {TEST_SET}; run python eval/export_results.py first.")

    from langchain_openai import ChatOpenAI

    model = ChatOpenAI(model="gpt-4o-mini", temperature=0)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with TEST_SET.open(encoding="utf-8", newline="") as source, OUTPUT.open(
        "w", encoding="utf-8", newline=""
    ) as target:
        reader = csv.DictReader(source)
        fields = ["question_id", "question", "reference_answer", "baseline_model", "answer", "hand_grade_correct"]
        writer = csv.DictWriter(target, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        for test in reader:
            reply = model.invoke(test["question"])
            writer.writerow({
                "question_id": test["question_id"],
                "question": test["question"],
                "reference_answer": test["reference_answer"],
                "baseline_model": "gpt-4o-mini",
                "answer": reply.content,
                "hand_grade_correct": "",
            })
            target.flush()
    print(f"Saved {OUTPUT.relative_to(ROOT)}; hand_grade_correct is intentionally blank pending review.")


if __name__ == "__main__":
    main()
