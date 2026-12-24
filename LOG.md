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

## 2026-12-09 - testing the program for custom questions 
- ran the query python ingest.py --query "*custom question*"
- the program returned the top 4 most relevant headings for that particular question
- for questions which are not related to the manual at all, they still return some results from manual.
- will start by building the streamlit interface for the chat bot

## 2026-12-09 - Building Streamlit interface in app.py
- Created a basic Streamlit app with a page title and a search box.
- Ran it using `streamlit run app.py`.
- Tried to build the search box so that it does not accept a blank input.
- Found an issue: the search button can still be clicked when the text box is empty.
- Trying to fix it. Will update in the next log entry.

## 2026-12-09 - Streamlit interface cont.
- Built the frontend of the chat page: title, caption, and a chat input box.
- Used `st.chat_input` instead of `st.text_input` with a button. An empty box should not be sent. Still need to test by pressing Enter on an empty box.
- Put the input in `st.container()` so it sits in the page, not pinned to the bottom.
- Added a check so that spaces-only input is ignored (`question.strip()`).
- The search call `query_index(question, k=4)` is a placeholder. The search is not connected yet, and nothing is shown on the page.
- Found unused imports (`build_index`, `CHROMA_DIR`, `DEFAULT_PATH`). To remove.
- Results disappear when a new question is asked. Fine for now. Will store the history in `st.session_state` later if needed.
- Next: connect the search function, then show the four results with their section numbers and titles.

## 2026-12-09 - Theme and query output
- Changed the page theme using `.streamlit/config.toml`. The change applies to the whole page, including the chat input.
- If needed the theme can be changed later accordingly.
- Restarted `streamlit run app.py` after the change so the new theme loaded.
- When a query is entered, the results currently print to the terminal instead of the page. The search call is working, but the page does not show the results yet.

## 2026-12-09 - Search results shown on the Streamlit page
- The page now shows the top 4 matching sections for a question.
- Replaced the placeholder in `app.py` with code that displays each result. If nothing matches, it shows a warning message.
- Changed `query_index` in `ingest.py` to return a list of dictionaries instead of printing. Each dictionary has the keys `section`, `title` and `text`:

```python
return [
    {
        "section": doc.metadata["section"],
        "title": doc.metadata["title"],
        "text": doc.page_content,
    }
    for doc in docs
]
```

- Each result appears on the page as a heading with its section number and title. Clicking it opens the passage.
- The `--query` command still works and prints the results in the terminal.

## 2026-12-09 - search score script (eval/run_eval.py)
- Wrote eval/run_eval.py. It runs each in_manual and depends_on_role question through `query_index(question, k=4)` and passes it if the expected section is among the 4 results. No chat model is used.
- Results are saved to eval/search_results.csv, which is added to .gitignore.
- Error: `python eval/run_eval.py` could not import `ingest`, because Python looks for imports in eval/ and not in pulse-help/. Fixed by adding the parent folder to `sys.path` before the import.
- Error: eval/questions.csv has only the header row and no questions, so the score was 0 of 0 instead of 22.
- Tested one made-up question through the script, and it returned 4 sections, so the search itself works from eval/.
- Next: fill in the 22 questions in eval/questions.csv and re-run.

## 2026-12-09 - search score results
- Added the 30 test questions to eval/questions.csv and ran `python eval/run_eval.py`.
- This test only checks the search, which uses the nomic-embed-text embedding model. The chat model (qwen2.5:7b) was not used.
- Search score: 21 of 22. All 18 in_manual questions passed, and 3 of the 4 depends_on_role questions passed.
- The only FAIL was question 21 (who can transfer ownership of a project or archive it). The expected section was 3.2 (The ABM section), but search put 4.10 "Changing Status, Ownership and Archiving" first. I am not sure if this test is correct or wrong but more or less it returns the correct data source.
- Added a short comment above each function in run_eval.py so it is easier to read. The code did not change.

## 2026-12-10 - Search test passed 22 of 22
- Kartik confirmed that section 3.5 ("Who Can Do What") is the correct answer for the ownership and archive question.
- Changed the expected section for question 21 in `eval/questions.csv` from 3.2 to 3.5.
- Re-ran `python eval/run_eval.py`. Search score: 22 of 22 (was 21 of 22 before the change).
- Sent the updated search results to Kartik and told him the next step is the answer step with qwen2.5:7b. Waiting for his confirmation before the full comparison.
- Next: add the model and the prompt in `answer.py`, show the answers on the page, then score the 30 questions by hand.

## 2026-12-10 - Answer step and updates.md
- Wrote `answer.py`. It takes a question, gets the top 4 sections from `query_index`, adds the starting prompt from the spec, and sends it to `qwen2.5:7b` through `ChatOllama` (temperature 0). It returns the answer and the section labels.
- Error: `python answer.py` failed with "Collection [manual] does not exist". The cause was that the Chroma index was missing in this copy, because `chroma/` is ignored by Git and is not carried by branches or pulls. Running `python ingest.py --build` fixed it. Running `--query` alone does not create the index.
- Added `load_updates()` in `answer.py`. It reads `data/updates.md` and adds it to the prompt as an UPDATE section, so Kartik's corrections override the manual. It is outside the four search results, so it does not take a slot.
- Tested the update with a few questions from the "manual is wrong" set (web address, overlapping time entries, Pending Approval tab).
- Next: show the answers on the Streamlit page, then run the 30 questions through `answer()` and mark each answer right or wrong by hand.

## 2026-12-10 - Model's answer shown on the Streamlit page
- The page now shows the model's answer first, then the sources. Each source is a box with the section number and title that opens to show the passage.
- If the manual has no answer, the page shows "I couldn't find this in the Pulse manual. Please ask your Pulse admin." in a blue box, with no sources.
- Error: `app.py` could not use `answer.py`, because importing it asked for a question in the terminal, and it did not return the passages. Fixed by running the terminal question only when `answer.py` is run directly, and by returning the passages as `matches`.
- The terminal still prints only the answer and sources, not the passage text.
- Tested on the page and in the terminal: "How do I log a break?" gave §7.3, and "How do I export to Jira?" gave the "couldn't find" reply. The page and the terminal matched.
- Still open: the browser-tab icon does not load, because `page_icon=":robot_face:"` is treated as a file name in this Streamlit version. Using `page_icon="🤖"` would fix it.

## 2026-12-11 - Running the 30 questions on qwen2.5:7b
- Wrote a python script in `run_answer.py` to run the 30 questions in the csv file and saved their outputs in answers.csv
- First ran the questions on qwen 2.5:7b and saved it's answers.
- Checked the timing of 'hello' on qwen 2.5:3b [3.397 seconds]
- Changed the model in answer.py to 2.5:3b
- Saved it's answers in answer.csv
- Saved 2.5:7b 's answers in answer2.csv

## 2026-12-11 - Marked the 3B and 7B answers, added timing and compared the models
- Drafted Right/Wrong/Unsure marks for all 30 answers from each model, using kartik's review and the 8 marking rules. Saved in `eval/marked_3b.csv` and `eval/marked_7b.csv`. They are drafts, so I still need to confirm them.
- Changed `answer.py` so it can take a model name, and added a `--model` option and a `seconds` column to `eval/run_answers.py`. Ran both models on all 30 questions, and their answers were exactly the same as the reviewed ones.
- Result: 7B got 19 of 30 right and 3B got 16, but 3B was faster (1.8 s vs 2.6 s on average). Neither model made up an answer, and none took over 30 seconds. Saved in `eval/model_comparison.csv`.
- Error: `answer.py` asked for a question when another file imported it, so `run_answers.py` got stuck. Fixed by running the terminal question only when `answer.py` is run directly.
- Still open: 13 marks across 12 questions are Unsure and need a decision. They are listed in `eval/marking_report.md`. The new output files are in `.gitignore` because they contain text from the manual.

## 2026-12-22 - Follow-up questions and multiple chats
- The bot now handles follow-up questions by rewriting them as full questions before searching the manual.
- Added several chats (chat1, chat2, ...) in a three-line menu, with delete buttons, and names and icons for the user and bot.
- Sources are now links on one line, separated by commas. Fixed the browser-tab icon.
- Re-ran the 30 test questions: same sources for all 30, 27 answers identical. Chats are still lost on page refresh.
