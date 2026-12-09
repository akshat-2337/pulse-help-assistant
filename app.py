"""Streamlit chat page for the help assistant."""

import streamlit as st
from ingest import query_index, build_index, CHROMA_DIR, DEFAULT_PATH

st.set_page_config(page_title="Pulse Help Assistant", page_icon=":robot_face:")
st.title("Pulse help assistant")
st.caption("Ask questions about the Pulse manual and get answers from the indexed content.")

with st.form("search_form", border=False):
    question = st.text_input("Ask a question about Pulse")
    submitted = st.form_submit_button("Search")  # pressing Enter in the box also submits

if submitted and question.strip():  # empty queries are ignored
    results = query_index(question, k=4)
    # show results here