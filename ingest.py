"""Split the Pulse manual into one piece per sub-section. Part 1: splitting only."""

import argparse
import io
import random
import re
import sys
from collections import Counter
from pathlib import Path

DEFAULT_PATH = Path(__file__).parent / "data" / "manual.md"
# "## 8.3 Logging a Break" -> number "8.3", title "Logging a Break" ("8." also works)

NUMBERED = re.compile(r"^#{1,6}\s+(\d+(?:\.\d+)*)\.?\s+(.*?)\s*$")
# any Markdown heading below the title level, numbered or not

ANY_HEADING = re.compile(r"^#{2,6}\s+\S")
# a numbered line that is not a Markdown heading, e.g. "4.10 Changing Status"

PLAIN_NUMBERED = re.compile(r"^\d+\.\d+\s+\S")
# a top-level numbered heading, e.g. "## 8. The Reviewer Workflow"
TOP_LEVEL = re.compile(r"^#{1,6}\s+\d+\.?\s")


# Reads the manual file and returns its lines.
def read_lines(path):
    """Read the file as UTF-8 and return its lines, each keeping its newline."""
    with open(path, encoding="utf-8") as f:
        return f.readlines()


# Checks if a line is a numbered heading and returns its number and title.
def parse_heading(line):
    """Return (number, title) if the line is a numbered Markdown heading, else None."""
    m = NUMBERED.match(line)
    return (m[1], m[2]) if m else None


# Splits the manual into one piece per numbered heading.
def split_manual(path):
    """Split the manual into pieces: {'section', 'title', 'text'} per sub-section.

    Every numbered heading (8. or 8.3) starts a piece, so a top-level heading
    keeps its intro text instead of joining the previous piece.
    Everything before the first piece goes into 'intro'. No line is dropped.
    """
    lines = read_lines(path)
    pieces = [{"section": "intro", "title": "(front matter)", "text": ""}]
    for line in lines:
        h = parse_heading(line)
        if h:
            pieces.append({"section": h[0], "title": h[1], "text": ""})
        pieces[-1]["text"] += line
    return pieces


# Returns a piece's text without its heading line.
def piece_body(piece):
    """Return the piece's text without its heading line (the intro has none)."""
    if piece["section"] == "intro":
        return piece["text"]
    return piece["text"].partition("\n")[2]


# Checks the split and returns warnings (empty, duplicate, cut tables, odd headings, lost lines).
def find_warnings(pieces, lines):
    """Return a list of warning strings about the split."""
    warnings = []
    for p in pieces:
        top_level = p["section"] != "intro" and "." not in p["section"]
        if not top_level and not piece_body(p).strip():  # heading-only top-level pieces are fine
            warnings.append(f"empty body: {p['section']} {p['title']}")
        for line in io.StringIO(p["text"]).readlines()[1:]:
            if TOP_LEVEL.match(line):
                warnings.append(f"top-level heading not at the start of a piece ({p['section']}): {line.rstrip()!r}")
    for section, n in Counter(p["section"] for p in pieces).items():
        if n > 1:
            warnings.append(f"duplicate section number: {section} ({n} pieces)")
    for a, b in zip(pieces, pieces[1:]):
        if a["text"].rstrip().rpartition("\n")[2].startswith("|") and b["text"].startswith("|"):
            warnings.append(f"table cut off between {a['section']} and {b['section']}")
    for line in lines:
        if ANY_HEADING.match(line) and not NUMBERED.match(line):
            warnings.append(f"unnumbered heading kept in current piece: {line.rstrip()!r}")
        elif PLAIN_NUMBERED.match(line):
            warnings.append(f"numbered line without '#', not split: {line.rstrip()!r}")
    kept = Counter(l for p in pieces for l in io.StringIO(p["text"]).readlines())
    for line, n in (Counter(lines) - kept).items():
        warnings.append(f"line missing from output ({n}x): {line.rstrip()!r}")
    return warnings


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")  # the Windows console defaults to cp1252
    parser = argparse.ArgumentParser(description="Split the manual and print a report.")
    parser.add_argument("--seed", type=int, default=42, help="seed for the random sample")
    parser.add_argument("--path", default=DEFAULT_PATH, help="manual file (default: data/manual.md)")
    args = parser.parse_args()

    pieces = split_manual(args.path)
    print(f"Pieces: {len(pieces)}\n")
    print(f"{'section':<8} {'title':<45} {'chars':>6}")
    for p in pieces:
        print(f"{p['section']:<8} {p['title'][:45]:<45} {len(p['text']):>6}")

    sample = random.Random(args.seed).sample(pieces, min(10, len(pieces)))
    print(f"\n--- 10 random pieces (seed {args.seed}) ---")
    for p in sample:
        print(f"\n===== {p['section']} | {p['title']} =====\n{p['text']}")

    print("\n--- Warnings ---")
    warnings = find_warnings(pieces, read_lines(args.path))
    print("\n".join(f"WARNING: {w}" for w in warnings) or "none")
