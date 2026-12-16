"""Answers a question about Pulse using only the manual.

It finds the best matching manual sections, puts them in a prompt, and asks the Ollama model to answer.
"""

from langchain_ollama import ChatOllama
from ingest import query_index
from pathlib import Path

updates_path = Path(__file__).parent / "data" / "updates.md"  # optional file of newer facts that override the manual


def load_updates():
    """Return the text of updates.md, or an empty string if the file does not exist."""
    if updates_path.exists():
        return updates_path.read_text(encoding="utf-8")
    return ""


# the instructions sent to the model; {sections} and {question} are filled in for each question
PROMPT = """You help people use Pulse, a project management tool.
Answer ONLY from the manual sections below. Do not use outside knowledge.
If an UPDATE section disagrees with the manual, follow the UPDATE.
If the sections do not answer the question, or it asks about the user's own data, reply with only this sentence and nothing else (never add it to an answer):
"I couldn't find this in the Pulse manual. Please ask your Pulse admin."
Use at most 5 short sentences or steps. End with the section number used.

Sections:
{sections}

Question: {question}
"""


def answer(question, model="qwen2.5:7b"):
    """Answer one question; returns the answer text, the source names and the matching sections."""
    # find the 4 manual sections closest to the question (searched in the ChromaDB index)
    matches = query_index(question, k=4)
    sections = "\n\n".join(f"§{m['section']} {m['title']}\n{m['text']}" for m in matches)

    updates = load_updates()
    if updates:
        sections += f"\n\nUPDATE (overrides the manual where they disagree)\n{updates}"

    prompt = PROMPT.format(sections=sections, question=question)

    llm = ChatOllama(model=model, temperature=0)  # temperature 0 gives the same answer every time
    reply = llm.invoke(prompt)

    # sources and matches are returned too, so app.py can show them under the answer
    sources = [f"§{m['section']} {m['title']}" for m in matches]
    return {"answer": reply.content, "sources": sources, "matches": matches}


# lets you try a question in the terminal; skipped when another file imports answer()
if __name__ == "__main__":
    ques = input("Ask a question about Pulse: ")
    print(answer(ques))

