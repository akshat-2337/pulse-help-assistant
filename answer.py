from langchain_ollama import ChatOllama
from ingest import query_index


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


def answer(question):
    #getting the 4 best matching sections from the manual via chromaDB
    matches = query_index(question, k=4)
    sections = "\n\n".join(f"§{m['section']} {m['title']}\n{m['text']}" for m in matches)

    #filling the prompt with the question and the matching sections
    prompt = PROMPT.format(sections=sections, question=question)

    #sending the prompt to LLM and getting the answer back
    llm = ChatOllama(model='qwen2.5:7b', temperature=0)
    reply = llm.invoke(prompt)

    #returning answer and sources
    sources = [f"§{m['section']} {m['title']}" for m in matches]
    return {"answer": reply.content, "sources": sources}

ques = input("Ask a question about Pulse: ")
print(answer(ques))