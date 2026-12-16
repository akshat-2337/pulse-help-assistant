"""Chat web page for the Pulse help assistant.

It shows each answer with its manual sections and a thumbs up/down button.
Every question, answer and rating is saved to logs/chat_log.csv.
Run with:  streamlit run app.py
"""

import csv
import uuid
from datetime import datetime
from pathlib import Path

import streamlit as st
from answer import answer

R4 = "I couldn't find this in the Pulse manual. Please ask your Pulse admin."  # the standard "not found" reply
LOG_PATH = Path(__file__).parent / "logs" / "chat_log.csv"
LOG_FIELDS = ["id", "time", "question", "answer", "sources", "rating"]  # no names or user details (rule R6)


def log_answer(item):
    """Add one row to the chat log (creating the file on first use); the rating starts empty."""
    LOG_PATH.parent.mkdir(exist_ok=True)
    new_file = not LOG_PATH.exists()
    with open(LOG_PATH, "a", encoding="utf-8-sig" if new_file else "utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=LOG_FIELDS)
        if new_file:
            writer.writeheader()
        writer.writerow({
            "id": item["id"],
            "time": datetime.now().isoformat(timespec="seconds"),
            "question": item["question"],
            "answer": item["answer"],
            "sources": "; ".join(item["sources"]),
            "rating": "",
        })


def save_rating(item_id):
    """Called when a thumb is clicked: store 'up' or 'down' in that answer's row of the log."""
    value = st.session_state.get(f"fb_{item_id}")  # 1 = thumbs up, 0 = thumbs down, None = cleared
    rating = {1: "up", 0: "down"}.get(value, "")
    with open(LOG_PATH, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    for row in rows:
        if row["id"] == item_id:
            row["rating"] = rating
    with open(LOG_PATH, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=LOG_FIELDS)
        writer.writeheader()
        writer.writerows(rows)


def show_item(item):
    """Show one question and its answer, then the sources and the thumbs up/down buttons."""
    with st.chat_message("user"):
        st.markdown(item["question"])
    with st.chat_message("assistant"):
        st.markdown(item["answer"])
        # the "not found" reply has no sources; every other answer lists its manual sections (rule R3)
        if item["answer"].strip() != R4:
            st.caption("Sources")
            for m in item["matches"]:
                with st.expander(f"§{m['section']} {m['title']}"):
                    st.markdown(m["text"])
        st.feedback("thumbs", key=f"fb_{item['id']}", on_change=save_rating, args=(item["id"],))


st.set_page_config(page_title="Pulse Help Assistant", page_icon=":robot_face:")
st.title("Pulse help assistant")
st.caption("Ask how to do something in Pulse. Answers come only from the Pulse manual.")

# page styling: hide the user and assistant chat icons, and colour the chosen thumb (green up, red down)
st.markdown("""
<style>
[data-testid="stChatMessageAvatarUser"], [data-testid="stChatMessageAvatarAssistant"] { display: none; }
[data-testid="stFeedback"] button[aria-label="Thumbs up"][aria-checked="true"] { color: #16A34A; }
[data-testid="stFeedback"] button[aria-label="Thumbs down"][aria-checked="true"] { color: #DC2626; }
</style>
""", unsafe_allow_html=True)

# Streamlit re-runs this script on every click, so past answers are kept in session_state to stay on the page
if "history" not in st.session_state:
    st.session_state.history = []

for item in st.session_state.history:
    show_item(item)

# the container keeps the input box right below the history instead of pinned to the bottom of the window
with st.container():
    question = st.chat_input("Ask a question about Pulse")

if question and question.strip():
    with st.spinner("Searching the manual and writing an answer..."):
        try:
            result = answer(question.strip())
        except Exception as e:  # for example, the Ollama model server is not running
            st.error(f"Could not get an answer: {e}")
            st.stop()
    item = {"id": uuid.uuid4().hex, "question": question.strip(), **result}
    log_answer(item)
    st.session_state.history.append(item)
    st.rerun()  # redraw the page so the new answer shows above the input box
