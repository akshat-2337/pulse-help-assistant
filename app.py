"""Streamlit chat page for the help assistant."""

import streamlit as st
from answer import answer

# the exact reply the model gives when the manual has no answer (R4)
NOT_FOUND = "I couldn't find this in the Pulse manual. Please ask your Pulse admin."

# page setup, title and caption
st.set_page_config(page_title="Pulse Help Assistant", page_icon=":robot_face:")
st.title("Pulse help assistant")
st.caption("Ask questions about the Pulse manual and get answers from the indexed content.")

# chat_input has a single built-in send button (Enter also submits) that is
# disabled until the box contains text. Placing it in a container keeps it
# inline on the page instead of pinned to the bottom.
with st.container():
    question = st.chat_input("Ask a question about Pulse")

# only answer when the box has real text, not just spaces
if question and question.strip():
    # search the manual and ask the model, with a spinner while it works
    with st.spinner("Looking through the manual..."):
        result = answer(question)

    # show the answer, or the R4 reply in a blue info box
    st.subheader("Answer")
    not_found = result["answer"].startswith("I couldn't find this")
    if not_found:
        st.info(NOT_FOUND)
    else:
        st.markdown(result["answer"])

    # show each matching section as a box that opens to the passage
    if not not_found:
        st.subheader("Sources")
        for m in result["matches"]:
            with st.expander(f"§{m['section']} {m['title']}"):
                st.markdown(m["text"])
