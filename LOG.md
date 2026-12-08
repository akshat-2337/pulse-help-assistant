# Development Log


## 2026-12-08 - Step 1: model check
- Tried: ollama run qwen2.5:7b "hello" (Python 3.14.5, Ollama version 0.40.21)
- Result: replied in about 10 seconds
- Decision: keep qwen2.5:7b

## 2026-12-08 - Step 2: pulse manual clean up
- converted the given doc file to a markdown file.
- removed all images 
- removed all bracketed placeholders


## 2026-12-08 - kartik sir's changes added to updates.md
- Additional comments regarding Capacity planning, reports, overlapping time entries,
- applying for leave, pending leave approval, MIS and task timeline reports, pulse web address 
- and passwords are added in the updates.md file

## 2026-12-08 - Step 3: manual splitter (ingest.py, part 1)
- wrote ingest.py so it splits the manual into one piece per sub-section (like 8.3), using only the standard library.
- it keeps every table whole, puts the cover page and contents in an "intro" piece, and prints a report with the piece table, 10 random pieces (--seed N) and warnings.
- first run failed because data/manual.md did not exist, the file was named "Pulse User Manual v2.3.md". Renamed it to manual.md and it ran fine.
- result: 44 pieces, no lines lost, all 11 tables intact. Two warnings: the unnumbered heading "#### Sections" (inside 4.5) and "4.10 Changing Status, Ownership and Archiving", which is plain text and not a heading, so it gets merged into 4.9.
- noticed 4.4 Board View has the same problem as 4.10 (bold text, not a heading), so it gets merged into 4.3. My script does not warn about this yet.
- decision: kept the rule that a top-level heading with sub-sections does not start its own piece. Side effect: e.g. "## 13. Settings You Can Change" ends up at the end of the 12 Leaves piece.
- drafted an email to sir about the heading issues. Checked the original docx and the same issues are there, so they come from the source and not from my conversion.
- re-converted the docx to markdown and replaced data/manual.md. No images. Only change: 9 lists are now numbered (1. 2. 3.) instead of bullets, plus one extra space removed in 4.2. Splitter results stayed the same.
- added one-line comments above each function in ingest.py (code not changed).
- still open: section 8 is missing and section 6 "Tasks" holds Day View text. Waiting for sir's reply.

