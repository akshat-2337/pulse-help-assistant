"""Compare the 3B and 7B models: marks from the reviewed answers, speed from the timed re-runs.

Reads eval/marked_3b.csv, eval/marked_7b.csv and eval/runs/answers_*_timed.csv,
prints the table and saves it to eval/model_comparison.csv.

Usage (from pulse-help/):
    python eval/compare_models.py
"""

import csv
import re
import sys
from collections import Counter
from pathlib import Path

EVAL_DIR = Path(__file__).resolve().parent
R4 = "I couldn't find this in the Pulse manual. Please ask your Pulse admin."
MODELS = [  # (model name, marked file, timed run, reviewed answers)
    ("qwen2.5:3b", "marked_3b.csv", "runs/answers_3b_timed.csv", "answers.csv"),
    ("qwen2.5:7b", "marked_7b.csv", "runs/answers_7b_timed.csv", "answers2.csv"),
]


def read_csv(path):
    """Return the rows of a CSV file as a list of dicts."""
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def same_text(a, b):
    """True if two answers are the same once runs of spaces and newlines are treated as one space."""
    return re.sub(r"\s+", " ", a).strip() == re.sub(r"\s+", " ", b).strip()


def summarise(model, marked, timed):
    """Return one comparison row for a model."""
    marks = Counter(r["mark"] for r in marked)
    invented = sum(r["type"] == "not_in_manual" and r["answer"].strip() != R4 for r in marked)
    seconds = [float(r["seconds"]) for r in timed]
    return {
        "model": model,
        "correct_of_30": marks["Right"],
        "wrong": marks["Wrong"],
        "unsure": marks["Unsure"],
        "invented_of_4": invented,
        "avg_seconds": round(sum(seconds) / len(seconds), 1),
        "slowest_seconds": round(max(seconds), 1),
        "over_30s": sum(s > 30 for s in seconds),
    }


def main():
    """Print the comparison, Right per type and answer differences; save eval/model_comparison.csv."""
    sys.stdout.reconfigure(encoding="utf-8")
    table = []
    for model, marked_file, timed_file, reviewed_file in MODELS:
        marked = read_csv(EVAL_DIR / marked_file)
        timed = read_csv(EVAL_DIR / timed_file)
        reviewed = read_csv(EVAL_DIR / reviewed_file)
        table.append(summarise(model, marked, timed))

        # Right per question type
        per_type = Counter(r["type"] for r in marked if r["mark"] == "Right")
        totals = Counter(r["type"] for r in marked)
        print(f"{model} Right per type: " + ", ".join(f"{t} {per_type[t]}/{n}" for t, n in totals.items()))

        # new run vs reviewed answer (the marks apply to the reviewed answer)
        differ = [i for i, (new, old) in enumerate(zip(timed, reviewed), 1) if new["answer"].strip() != old["answer"].strip()]
        spacing_only = [i for i in differ if same_text(timed[i - 1]["answer"], reviewed[i - 1]["answer"])]
        print(f"{model} new answers that differ from {reviewed_file}: {len(differ)} of {len(timed)} "
              f"(ids {differ}); spacing only: {spacing_only}\n")

    with open(EVAL_DIR / "model_comparison.csv", "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(table[0]))
        writer.writeheader()
        writer.writerows(table)

    print(" | ".join(table[0]))
    for row in table:
        print(" | ".join(str(v) for v in row.values()))
    print(f"\nSaved {EVAL_DIR / 'model_comparison.csv'}")


if __name__ == "__main__":
    main()
