# Development Log


## 2026-12-08 - model check
- Tried: ollama run qwen2.5:7b "hello" (Python 3.14.5, Ollama version 0.40.21)
- Result: replied in about 10 seconds
- Decision: keep qwen2.5:7b

## 2026-12-08 - pulse manual clean up
- converted the given doc file to a markdown file.
- removed all images 
- removed all bracketed placeholders


## 2026-12-08 - kartik sir's changes added to updates.md
- Additional comments regarding Capacity planning, reports, overlapping time entries,
- applying for leave, pending leave approval, MIS and task timeline reports, pulse web address 
- and passwords are added in the updates.md file

## 2026-12-08 - manual splitter (ingest.py, part 1)
- wrote ingest.py to split the manual into one piece per sub-section (like 8.3). Tables stay whole, and the cover page and contents go into an "intro" piece.
- ran it on data/manual.md (renamed from "Pulse User Manual v2.3.md"). Result: 44 pieces, no lines lost, all 11 tables intact.
- 2 warnings: the unnumbered heading "#### Sections" (inside 4.5), and "4.10 Changing Status, Ownership and Archiving", which is plain text and not a heading, so it gets merged into 4.9. 4.4 Board View has the same problem and gets merged into 4.3.
- the same issues are in the original docx, so they come from the source. Drafted an email to sir about them.
- decision: a top-level heading with sub-sections does not start its own piece, as the spec says. So "## 13. Settings You Can Change" ends up at the end of the 12 Leaves piece.
- re-converted the docx to markdown and replaced data/manual.md. No images. Only change: 9 lists are now numbered instead of bulleted.
- added one-line comments above each function in ingest.py.
- still open: section 8 is missing, and section 6 "Tasks" holds Day View text. Waiting for sir's reply.

## 2026-12-08 - manual fixed after sir's reply
- sir said 4.4 and 4.10 are just formatting errors, so both are now proper headings.
- "Sections" is part of 4.5 and not a separate sub-heading, so it is now a bold label inside 4.5.
- section 8 was missed by mistake, so sections 9 to 13 are renumbered to 8 to 12 (Reviewer Workflow, Reports, Notifications, Leaves, Settings). Sub-numbers like 8.1 and 12.3 are updated too.
- section 6 is renamed from "Tasks" to "Day View", as it is on the production version.
- fixed the references that pointed to the wrong sections: "see 6.1" is now 5.1, "Part 2, Section 6" is now Section 5, "Part 2, 6.6" is now 5.6, and the "Part 3, Section 9" and "Section 12" references now point to Sections 8 and 11.
- re-ran ingest.py: 46 pieces (4.4 and 4.10 are now their own pieces), no warnings, no lines lost.
- only data/manual.md was changed. The docx in Downloads still has the old numbering, and updates.md still uses the old section numbers (§7.4, §13.2 and so on).

## 2026-12-08 - further changes
- top-level headings with sub-sections (like "## 3. Roles at a Glance" and "## 8. The Reviewer Workflow") were still stuck at the end of the previous piece. Changed ingest.py so every numbered heading starts its own piece. This overrides the earlier decision above.
- added a warning for any numbered heading found inside a piece, because the old warnings could not catch this.
- re-ran ingest.py: 56 pieces, no warnings. Headings 2, 3, 4, 5, 7, 8, 9 and 12 are now their own pieces, and 11.1 and 11.2 are split out of Leaves.
- 7.5 is now only about editing or removing a time log, and the reviewer text moved to piece 8.
- NOTE: a few pieces have only a heading and no real text (2 Getting Started, 11 Leaves, and the intro). Plan: skip pieces with under 40 characters of text when loading ChromaDB, so they don't take a search slot.
- still open: updates.md still uses the old section numbers.

## 2026-12-08 - loading the manual into ChromaDB (ingest.py, part 2)
- checked the installed packages: langchain-chroma 1.2.0, langchain-ollama 1.2.0, chromadb 1.5.9. The names we planned to use (OllamaEmbeddings(model=...), Chroma, similarity_search) all match.
- added build_index to ingest.py. It skips the intro and any piece with under 40 characters of text, and prints what it skipped.
- each piece is turned into vectors with nomic-embed-text, using "§section title" plus the piece text. The original piece text is what gets saved.
- LangChain's Chroma cannot save different text from what it turns into vectors, so the pieces are added with chromadb directly. Searching still goes through LangChain's Chroma.
- the index is saved in chroma/. The old collection is deleted before each build, so running it again never makes duplicates.
- added two flags: --build rebuilds the index, and --query "text" prints the top 4 matches as section | title. No chat model is used. Running with no flag still prints the old report.
- ran --build: 53 pieces stored. Skipped: intro, 2 Getting Started, 11 Leaves.
- ran --build a second time: still 53 pieces, so no duplicates.
- tested 5 questions. The right section came first every time:
  - "How do I log a break?" -> 7.3 Logging a Break
  - "forgot to start my timer, now what?" -> 7.1 The Live Timer (7.2 Backlogged Entries came second)
  - "how do I apply for leave" -> 11.2 Applying for Leave
  - "who can approve my task" -> 8.2 If You Are the Assignee
  - "how do I create a project" -> 4.2 Creating a Project
- NOTE: nomic-embed-text works better with "search_document: " and "search_query: " added in front of the text. Not added yet. Could help if search results get worse.
- still open: qwen2.5:7b is not used yet. It will write the answers from the top matches.
