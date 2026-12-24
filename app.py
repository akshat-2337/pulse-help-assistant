"""Chat web page for the Pulse help assistant.

It shows each answer with its manual sections and a thumbs up/down button.
You can ask follow-up questions, and keep several chats in the menu on the left.
Chats live only in memory: they are gone when the page is refreshed or the app is stopped.
Every question, answer and rating is saved to logs/chat_log.csv.
Run with:  streamlit run app.py
"""

import csv
import threading
import uuid
from datetime import datetime
from pathlib import Path

import streamlit as st
from answer import answer

R4 = "I couldn't find this in the Pulse manual. Please ask your Pulse admin."  # the standard "not found" reply
LOG_PATH = Path(__file__).parent / "logs" / "chat_log.csv"
LOG_FIELDS = ["id", "time", "question", "answer", "sources", "rating"]  # no names or user details (rule R6)

# the two profiles shown in the chat: a name and a small round picture (any emoji or image file works)
USER = {"name": "You", "avatar": ":material/person:"}
BOT = {"name": "Pulse Assistant", "avatar": ":material/smart_toy:"}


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


def save_rating(item):
    """Called when a thumb is clicked: store 'up' or 'down' in that answer's row of the log."""
    value = st.session_state.get(f"fb_{item['id']}")  # 1 = thumbs up, 0 = thumbs down, None = cleared
    item["rating"] = value  # remembered here too, so the thumb is still coloured after switching chats
    rating = {1: "up", 0: "down"}.get(value, "")
    with open(LOG_PATH, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    for row in rows:
        if row["id"] == item["id"]:
            row["rating"] = rating
    with open(LOG_PATH, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=LOG_FIELDS)
        writer.writeheader()
        writer.writerows(rows)


def new_chat():
    """Add an empty chat to the list and open it. Chats are named chat1, chat2, ... in the order they are made."""
    chats = st.session_state.chats
    # count every chat ever made, so a new chat never gets the name of one that is still in the list
    st.session_state.made = st.session_state.get("made", len(chats)) + 1
    chats.append({"name": f"chat{st.session_state.made}", "items": []})  # change the name here to label chats differently
    st.session_state.current = len(chats) - 1


def open_chat(index):
    """Called when a chat in the menu is clicked."""
    st.session_state.current = index


def delete_chat(index):
    """Called when the x next to a chat is clicked. Its rows in the chat log are kept."""
    chats = st.session_state.chats
    del chats[index]
    if not chats:  # there is always at least one chat to type in
        new_chat()
    elif st.session_state.current > index or st.session_state.current == len(chats):
        st.session_state.current -= 1  # the open chat moved up one place, or the last chat was open and is gone


def show_menu():
    """The menu on the left: a New chat button and the list of chats, each with an x to delete it."""
    with st.sidebar:
        st.button("New chat", icon=":material/add:", on_click=new_chat, width="stretch")
        st.caption("Chats")
        for i, chat in enumerate(st.session_state.chats):
            is_open = i == st.session_state.current
            with st.container(horizontal=True, gap="small", vertical_alignment="center"):
                st.button(chat["name"], key=f"chat_{i}", on_click=open_chat, args=(i,), width="stretch",
                          type="secondary" if is_open else "tertiary")  # the open chat is highlighted
                st.button("", key=f"delete_{i}", icon=":material/close:", help=f"Delete {chat['name']}",
                          on_click=delete_chat, args=(i,), type="tertiary")


def get_answer(item, earlier):
    """Answer a waiting question, using the earlier questions of the same chat, and save it to the log."""
    # if you leave a chat and come back while it is answering, two runs of this script are active at once;
    # the lock makes the second one wait for the first answer, so the question is not asked and logged twice
    with item["lock"]:
        if "answer" not in item and "error" not in item:
            ask_model(item, earlier)


def ask_model(item, earlier):
    """Get the answer from answer.py and store it in the item, or store the error message."""
    history = [(e["full_question"], e["answer"]) for e in earlier if e.get("full_question")]  # skips greetings and errors
    try:
        item.update(answer(item["question"], history=history))
    except Exception as e:  # for example, the Ollama model server is not running
        item["error"] = f"Could not get an answer: {e}"
    else:
        log_answer(item)


def show_item(item, earlier):
    """Show one question and its answer, then the sources and the thumbs up/down buttons."""
    with st.chat_message("user", avatar=USER["avatar"]):
        st.markdown(f"**{USER['name']}**")
        st.markdown(item["question"])
    with st.chat_message("assistant", avatar=BOT["avatar"]):
        st.markdown(f"**{BOT['name']}**")
        if "answer" not in item and "error" not in item:  # a new question: answer it now, below the question
            with st.spinner("Searching the manual and writing an answer..."):
                get_answer(item, earlier)
        if "error" in item:
            st.error(item["error"])
            return
        st.markdown(item["answer"])
        # greetings and the "not found" reply have no sources; other answers list their manual sections (rule R3)
        if item["matches"] and item["answer"].strip() != R4:
            st.caption("Sources")
            with st.container(key=f"sources_{item['id']}", horizontal=True, gap=None):
                for m in item["matches"]:  # each source is a text link; clicking it opens the manual passage
                    with st.popover(f"§{m['section']} {m['title']}", type="tertiary"):
                        st.markdown(m["text"])
        key = f"fb_{item['id']}"
        if key not in st.session_state:  # Streamlit forgets the thumb when another chat is open, so put it back
            st.session_state[key] = item.get("rating")
        st.feedback("thumbs", key=key, on_change=save_rating, args=(item,))


st.set_page_config(page_title="Pulse Help Assistant", page_icon="🤖", initial_sidebar_state="collapsed")
st.title("Pulse help assistant")
st.caption("Ask how to do something in Pulse. Answers come only from the Pulse manual.")

# page styling: colour the chosen thumb (green up, red down), and turn Streamlit's own open/close
# sidebar buttons into a 3-line menu button that stays at the top left, and make the sources look like links
st.markdown("""
<style>
[data-testid="stFeedback"] button[aria-label="Thumbs up"][aria-checked="true"] { color: #16A34A; }
[data-testid="stFeedback"] button[aria-label="Thumbs down"][aria-checked="true"] { color: #DC2626; }
[class*="st-key-sources_"] [data-testid="stPopover"] button { color: #1F6FEB; padding: 0; min-height: 1.75rem; }
[class*="st-key-sources_"] > *:not(:last-child)::after { content: ","; margin-right: 0.4rem; align-self: center; }
[class*="st-key-sources_"] > * { display: flex; flex-direction: row; gap: 0; }
[class*="st-key-sources_"] [data-testid="stPopover"] button:hover { text-decoration: underline; }
[class*="st-key-sources_"] [data-testid="stPopover"] button > div { margin: 0; }
[class*="st-key-sources_"] [data-testid="stPopover"] button > div > div:last-child { display: none; }
[data-testid="stExpandSidebarButton"] [data-testid="stIconMaterial"],
[data-testid="stSidebarCollapseButton"] [data-testid="stIconMaterial"] {
    font-size: 0; width: 20px; height: 14px;
    background: linear-gradient(#111827 0 2px, transparent 2px 6px, #111827 6px 8px, transparent 8px 12px, #111827 12px 14px);
}
[data-testid="stSidebarCollapseButton"] { visibility: visible !important; display: block !important; position: absolute; left: -2px; top: 16px; }
</style>
""", unsafe_allow_html=True)

# Streamlit re-runs this script on every click, so the chats are kept in session_state to stay on the page
if "chats" not in st.session_state:
    st.session_state.chats = []
    new_chat()

show_menu()
items = st.session_state.chats[st.session_state.current]["items"]

for n, item in enumerate(items):
    show_item(item, items[:n])

# the container keeps the input box right below the history instead of pinned to the bottom of the window
with st.container():
    question = st.chat_input("Ask a question about Pulse")

if question and question.strip():
    items.append({"id": uuid.uuid4().hex, "question": question.strip(), "lock": threading.Lock()})
    st.rerun()  # redraw the page: the question shows at once and show_item() fetches its answer
