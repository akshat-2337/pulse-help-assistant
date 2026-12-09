"""Search score: check whether the right manual section is in the top 4 search results."""

import csv
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))  # the script lives in eval/, ingest.py is one folder up
from ingest import query_index  # noqa: E402

QUESTIONS = ROOT / "eval" / "questions.csv"
RESULTS = ROOT / "eval" / "search_results.csv"
# only these types have one right section; not_in_manual and manual_wrong are ignored
SCORED_TYPES = ("in_manual", "depends_on_role")
K = 4  # how many search results to check per question


# Reads questions.csv and returns every row as a dict (keys are the column names).
def load_questions(path):
    """Read the questions CSV as UTF-8 and return its rows as dicts."""
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


# Searches the manual for one question and marks it PASS if the expected section
# is among the top 4 sections returned, otherwise FAIL.
def score_question(row):
    """Search for the question and return the row plus the returned sections and PASS/FAIL."""
    sections = [str(r["section"]) for r in query_index(row["question"], k=K)]
    result = "PASS" if str(row["expected_section"]).strip() in sections else "FAIL"
    return {**row, "returned_sections": sections, "result": result}


# Prints the results as a table, one line per question (long questions are cut to 50 chars).
def print_table(results):
    """Print one line per question: id, type, question, expected, returned sections, result."""
    print(f"{'id':<5} {'type':<16} {'question':<50} {'expected':<9} {'returned':<24} result")
    for r in results:
        returned = ", ".join(r["returned_sections"])
        print(f"{r['id']:<5} {r['type']:<16} {r['question'][:50]:<50} "
              f"{r['expected_section']:<9} {returned:<24} {r['result']}")


# Saves the full results to search_results.csv so they can be opened in Excel.
def save_results(results, path):
    """Write the results to a CSV with the returned sections joined by '; '."""
    fields = ["id", "type", "question", "expected_section", "returned_sections", "result"]
    with open(path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        for r in results:
            writer.writerow({**r, "returned_sections": "; ".join(r["returned_sections"])})


# Picks the scored questions, runs the search for each, and prints the table,
# the score per type, and the FAIL rows.
def main():
    """Score every in_manual and depends_on_role question and print the report."""
    sys.stdout.reconfigure(encoding="utf-8")  # the Windows console defaults to cp1252
    rows = [r for r in load_questions(QUESTIONS) if r["type"] in SCORED_TYPES]
    skipped = [r for r in rows if not r["expected_section"].strip()]
    results = [score_question(r) for r in rows if r["expected_section"].strip()]

    print_table(results)
    passed = [r for r in results if r["result"] == "PASS"]
    print(f"\nSearch score: {len(passed)} of {len(results)}")
    total = Counter(r["type"] for r in results)
    ok = Counter(r["type"] for r in passed)
    for t in SCORED_TYPES:
        print(f"  {t}: {ok[t]} of {total[t]}")
    print(f"Skipped (no expected_section): {len(skipped)}")

    print("\nFAIL rows:")
    fails = [r for r in results if r["result"] == "FAIL"]
    for r in fails:
        print(f"  {r['id']} [{r['type']}] {r['question']}\n"
              f"      expected {r['expected_section']}, got {', '.join(r['returned_sections'])}")
    if not fails:
        print("  none")

    save_results(results, RESULTS)
    print(f"\nSaved: {RESULTS}")


if __name__ == "__main__":
    main()
