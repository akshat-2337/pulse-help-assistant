from langchain_ollama import ChatOllama
from ingest import query_index
from pathlib import Path

updates_path =  Path(__file__).parent / "data" / "updates.md"


#function to return 
def load_updates():
    if updates_path.exists():
        return updates_path.read_text(encoding="utf-8")
    return ""



PROMPT = """You help people use Pulse, a project management tool.
Answer ONLY from the manual sections below. Do not use outside knowledge.
If an UPDATE section disagrees with the manual, follow the UPDATE.
If the sections do not answer the question, or it asks about the user's own data, reply exactly:
"I couldn't find this in the Pulse manual. Please ask your Pulse admin."
Use at most 5 short sentences or steps. End with the section number used.

Sections:
{sections}

Question: {question}
"""


def answer(question, model="qwen2.5:7b"):
    """Answer the question from the manual with the given Ollama model; returns answer, sources and matches."""
    #getting the 4 best matching sections from the manual via chromaDB
    matches = query_index(question, k=4)
    sections = "\n\n".join(f"§{m['section']} {m['title']}\n{m['text']}" for m in matches)

    updates = load_updates()
    if updates:
        sections += f"\n\nUPDATE (overrides the manual where they disagree)\n{updates}"

    #filling the prompt with the question and the matching sections
    prompt = PROMPT.format(sections=sections, question=question)

    #sending the prompt to LLM and getting the answer back
    llm = ChatOllama(model=model, temperature=0)
    reply = llm.invoke(prompt)

    #returning answer and sources and matches for displaying on the streamlit page
    sources = [f"§{m['section']} {m['title']}" for m in matches]
    return {"answer": reply.content, "sources": sources, "matches": matches}

# only ask in the terminal when run directly, not when another file imports answer()
if __name__ == "__main__":
    ques = input("Ask a question about Pulse: ")
    print(answer(ques))

