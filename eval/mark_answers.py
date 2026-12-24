"""Write draft Right/Wrong/Unsure marks for the reviewed 3B and 7B answers.

The marks come from the mentor's review (Pulse_answers_formatted_checked.xlsx, sheet Compare)
and the marking rules 1-8. Rules 1 and 7 are checked in code; the rest are in MARKS below.
These are drafts: the developer reviews and confirms them.

Usage (from pulse-help/):
    python eval/mark_answers.py
"""

import csv
import sys
from pathlib import Path

EVAL_DIR = Path(__file__).resolve().parent
R4 = "I couldn't find this in the Pulse manual. Please ask your Pulse admin."

# id -> (3B mark, 3B reason, 7B mark, 7B reason). Rows decided by rule 1 or 7 are filled in by code.
MARKS = {
    1: ("Right", "Rule 5: mentor chose 1, comment 'both are comparable'",
        "Right", "Rule 5: mentor chose 1, comment 'both are comparable'"),
    2: ("Right", "Rule 6: mentor chose 1 ('Step by step answer')",
        "Unsure", "Rule 6: mentor chose 1 ('Step by step answer'), this one not judged"),
    3: ("Unsure", "Rule 6: mentor chose 2 ('Covered the task preview as well'), this one not judged",
        "Right", "Rule 6: mentor chose 2 ('Covered the task preview as well')"),
    4: ("Right", "Rule 6: mentor chose 1 ('Step by step answer')",
        "Unsure", "Rule 6: mentor chose 1 ('Step by step answer'), this one not judged"),
    5: ("Wrong", "Rule 2: mentor chose Neither (should start from open task -> time log)",
        "Wrong", "Rule 2: mentor chose Neither (should start from open task -> time log)"),
    6: ("Unsure", "Rule 6: mentor chose 2 ('better covered'), this one not judged",
        "Right", "Rule 6: mentor chose 2 ('better covered', first paragraph a bit overkill)"),
    7: ("Right", "Rule 6: mentor chose 1", None, None),
    8: ("Wrong", "Rule 4: wrong direction, mentor: '#1 answers if they were a reviewer on the task'",
        "Right", "Rule 6: mentor chose 2"),
    9: ("Wrong", "Rule 2: mentor chose Neither",
        "Wrong", "Rule 2: mentor chose Neither ('2 is better, but the first line is wrong')"),
    10: ("Unsure", "Rule 6: mentor chose 2 (1 'doesn't cover the steps in detail for reviewer'), not judged wrong",
         "Right", "Rule 6: mentor chose 2"),
    11: ("Unsure", "Rule 6: mentor chose 2 ('explaian task status'), this one not judged",
         "Right", "Rule 6: mentor chose 2 ('explaian task status')"),
    12: ("Right", "Rule 3: mentor 'both are fine'", "Right", "Rule 3: mentor 'both are fine'"),
    13: ("Unsure", "Rule 6: mentor chose 2, but 2 is Wrong by rule 1, so this one is not judged", None, None),
    14: ("Unsure", "Rule 6: mentor chose 2 ('first one is vague'), vague is not marked wrong",
         "Right", "Rule 6: mentor chose 2 ('mentions exactly where they can find it')"),
    15: ("Right", "Rule 3: mentor 'both are fine'", "Right", "Rule 3: mentor 'both are fine'"),
    16: ("Unsure", "Rule 6: mentor chose 2 ('Step by step answer'), this one not judged",
         "Right", "Rule 6: mentor chose 2 ('Step by step answer')"),
    17: ("Right", "Rule 6: mentor chose 1 (no comment)",
         "Unsure", "Rule 6: mentor chose 1 (no comment), this one not judged"),
    18: ("Wrong", "Rule 2: mentor chose Neither ('ideally it should say only admins can do so')",
         "Wrong", "Rule 2: mentor chose Neither ('ideally it should say only admins can do so')"),
    19: ("Unsure", "Rule 8: does not list the cards in expected_answer, so cannot tell; mentor chose 2",
         "Right", "Rule 8: lists the cards and 'BMs only' as in expected_answer; mentor chose 2"),
    20: ("Wrong", "Rule 4: mentor '#1 has quoted incorrectly'",
         "Right", "Rule 8: says No as expected; mentor chose 2 (note: says 'BMs and above', expected says ABMs and BMs)"),
    21: ("Unsure", "Rule 8: does not name the roles in expected_answer (ABMs for projects they own), cannot tell",
         "Unsure", "Rule 8: says 'only the owner', expected_answer names ABMs and says verify who else; mentor chose 2 for the how-to"),
    22: ("Right", "Rule 8: matches expected_answer (Analysts assign to Analysts); mentor chose 1",
         "Wrong", "Rule 4: mentor '#2 has quoted incorrectly'"),
    27: ("Right", "Rule 8: matches expected_answer (allowed as multitasking blocks); mentor chose 1", None, None),
    28: ("Right", "Rule 8: matches expected_answer (multiple date ranges allowed)",
         "Right", "Rule 8: matches expected_answer (multiple date ranges allowed); mentor chose 2"),
    29: ("Right", "Rule 8: matches expected_answer (only fellow Analysts); mentor 'confusing to read', not wrong",
         "Right", "Rule 8: matches expected_answer (only fellow Analysts); mentor chose 2"),
    30: ("Right", "Rule 3: mentor 'both are fine'", "Right", "Rule 3: mentor 'both are fine'"),
}


def read_csv(path):
    """Return the rows of a CSV file as a list of dicts."""
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def auto_mark(answer, qtype):
    """Return (mark, reason) for rules 1 and 7, or None if neither rule decides the answer."""
    text = answer.strip()
    if R4 in text and text != R4:
        return "Wrong", "Rule 1: contains the R4 reply and other content"
    if qtype == "not_in_manual":
        if text == R4:
            return "Right", "Rule 7: exactly the R4 reply"
        return "Wrong", "Rule 7: not the R4 reply (invented answer)"
    return None


def mark_model(questions, answers, slot):
    """Return the marked rows for one model; slot 0 = 3B columns in MARKS, 1 = 7B."""
    rows = []
    for q, a in zip(questions, answers):
        qid = int(q["id"])
        auto = auto_mark(a["answer"], q["type"])
        table = MARKS.get(qid, (None,) * 4)[slot * 2: slot * 2 + 2]
        mark, reason = auto if auto else table
        if mark is None:
            sys.exit(f"no mark for id {qid}")
        rows.append({"id": qid, "type": q["type"], "question": q["question"], "answer": a["answer"],
                     "reference_sections": a["reference_sections"], "mark": mark, "reason": reason})
    return rows


def main():
    """Mark answers.csv (3B) and answers2.csv (7B) and save eval/marked_3b.csv and eval/marked_7b.csv."""
    sys.stdout.reconfigure(encoding="utf-8")
    questions = read_csv(EVAL_DIR / "questions.csv")
    for slot, (src, out) in enumerate([("answers.csv", "marked_3b.csv"), ("answers2.csv", "marked_7b.csv")]):
        rows = mark_model(questions, read_csv(EVAL_DIR / src), slot)
        with open(EVAL_DIR / out, "w", encoding="utf-8-sig", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
        counts = {m: sum(r["mark"] == m for r in rows) for m in ("Right", "Wrong", "Unsure")}
        print(f"{out}: {counts}")


if __name__ == "__main__":
    main()
