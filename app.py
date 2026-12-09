"""Streamlit chat page for the help assistant."""

import streamlit as st
from ingest import query_index, build_index, CHROMA_DIR, DEFAULT_PATH

st.set_page_config(page_title="Pulse Help Assistant", page_icon=":robot_face:")
st.title("Pulse help assistant")
st.caption("Ask questions about the Pulse manual and get answers from the indexed content.")

# chat_input has a single built-in send button (Enter also submits) that is
# disabled until the box contains text. Placing it in a container keeps it
# inline on the page instead of pinned to the bottom.
with st.container():
    question = st.chat_input("Ask a question about Pulse")

if question and question.strip():
    results = query_index(question, k=4)
    if not results:
        st.warning("No matching sections found.")
    for r in results:
        st.subheader(f"§{r['section']} {r['title']}")
        with st.expander("Show passage"):
            st.markdown(r["text"])
