"""Run the test questions through the chatbot and save question, answer and reference sections to a CSV.

Usage (from pulse-help/):
    python eval/run_answers.py
    python eval/run_answers.py --questions eval/questions.csv --out eval/answers.csv
    python eval/run_answers.py --model qwen2.5:3b --out eval/runs/answers_3b_timed.csv
"""

import argparse
import csv
import sys
import time
from pathlib import Path

# import answer.py from the parent folder (pulse-help/).
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from answer import answer  # noqa: E402

EVAL_DIR = Path(__file__).resolve().parent


def read_questions(path):
    """Return the list of question texts from the CSV (uses the 'question' column)."""
    with open(path, encoding="utf-8-sig", newline="") as f:
        return [row["question"].strip() for row in csv.DictReader(f) if row["question"].strip()]


def main():
    sys.stdout.reconfigure(encoding="utf-8")  # the Windows console defaults to cp1252
    parser = argparse.ArgumentParser(description="Run the questions through the ollama model and save the answers.")
    parser.add_argument("--questions", default=EVAL_DIR / "questions.csv", help="input CSV with a 'question' column")
    parser.add_argument("--out", default=EVAL_DIR / "answers2.csv", help="output CSV")
    parser.add_argument("--model", default="qwen2.5:7b", help="Ollama chat model to answer with")
    args = parser.parse_args()

    questions = read_questions(args.questions)
    print(f"Running {len(questions)} questions with {args.model}...\n")

    rows = []
    start_all = time.time()
    for i, q in enumerate(questions, start=1):
        start = time.perf_counter()  # times the whole answer() call: search + model
        try:
            result = answer(q, model=args.model)
            text = result["answer"].strip()
            sources = "; ".join(result["sources"])
        except Exception as e:  # keep going so one failure does not lose the rest
            text = f"ERROR: {e}"
            sources = ""
        seconds = time.perf_counter() - start
        print(f"[{i}/{len(questions)}] {seconds:.1f}s  {q}")
        rows.append({"question": q, "answer": text, "reference_sections": sources, "seconds": f"{seconds:.2f}"})

    # create the output folder (e.g. eval/runs/) if it is not there yet
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    # utf-8-sig so Excel shows the section sign and other characters correctly
    with open(args.out, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["question", "answer", "reference_sections", "seconds"])
        writer.writeheader()
        writer.writerows(rows)

    print(f"\nSaved {len(rows)} rows to {args.out} in {time.time() - start_all:.0f}s")


if __name__ == "__main__":
    main()