"""Answers a question about Pulse using only the manual.

It finds the best matching manual sections, puts them in a prompt, and asks the Ollama model to answer.
For a follow-up question it also uses the earlier messages of the same chat.
"""

import re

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


# used only for follow-ups: turns "can I edit it later?" into a question that makes sense on its own.
# The full question is then searched and answered like any other, so the chat itself is never used as a source of facts.
REWRITE_PROMPT = """Rewrite the user's last message as a question that makes sense without the conversation.
- Always write what the user is asking. Never write the answer or the steps.
- Replace words like "it", "that", "them", "there" or "step 2" with what they refer to.
- Keep the user's own words and meaning. Never go back to an earlier question.
- If the message already makes sense alone, or changes topic, copy it exactly.
Reply with only the rewritten question.

Example conversation:
User: how do I add a comment to a task?
Assistant: Open the task, type in the comment box and click Post.
"can I remove it?" -> can I remove a comment from a task?
"what about on a project?" -> how do I add a comment to a project?
"how do I send them to Trello?" -> how do I send task comments to Trello?
"where are the reports?" -> where are the reports?

Real conversation:
{conversation}
"{question}" ->"""

MAX_TURNS = 4  # how many earlier questions and answers the model sees
MAX_CHARS = 600  # longest piece of each one, so the rewrite prompt stays small and quick

# messages that are only a greeting or a thank you get a fixed reply, because the manual has no answer for them
GREETING = re.compile(r"(hi|hello|hey|good (morning|afternoon|evening))( there)?[\s!.]*", re.IGNORECASE)
THANKS = re.compile(r"((ok|okay|great|perfect)[\s,]+)?(thanks|thank you|thankyou|thx)( a lot| so much| very much)?[\s!.]*", re.IGNORECASE)


def small_talk(message):
    """Return a fixed reply if the message is only a greeting or a thank you, otherwise None."""
    if GREETING.fullmatch(message):
        return "Hello! What would you like to know about Pulse?"
    if THANKS.fullmatch(message):
        return "You're welcome! Ask me if you need anything else about Pulse."
    return None


# messages that only ask for the last answer in another style, such as "make it shorter" or "explain that more simply"
STYLE = re.compile(
    r"(please |can you |could you )*((make|explain|say|put|keep) )?((it|that|this) )?(again )?(in )?(a )?(much |more )?"
    r"(?P<style>short|shorter|brief|briefly|simple|simpler|simply|simple words|simple terms|simple way)( please)?[\s?!.]*",
    re.IGNORECASE,
)


def style_wish(message):
    """Return an extra instruction if the message only asks for a shorter or simpler answer, otherwise an empty string."""
    m = STYLE.fullmatch(message)
    if not m:
        return ""
    if m["style"].lower().startswith("simpl"):
        return " Explain it in very simple words."
    return " Answer in one short sentence."


def format_history(history):
    """Turn the latest (question, answer) pairs into plain text for the prompt."""
    return "\n".join(f"User: {q[:MAX_CHARS]}\nAssistant: {a[:MAX_CHARS]}" for q, a in history[-MAX_TURNS:])


def answer(question, model="qwen2.5:7b", history=None):
    """Answer one question; returns the answer text, the source names and the matching sections.

    history is a list of earlier (full_question, answer) pairs from the same chat; without it the question stands alone.
    full_question in the result is the question as it was searched, for example "can I edit a break?" for "can I edit it?".
    """
    reply = small_talk(question)
    if reply:
        return {"answer": reply, "sources": [], "matches": [], "full_question": ""}

    llm = ChatOllama(model=model, temperature=0)  # temperature 0 gives the same answer every time

    # a follow-up is first turned into a full question; the first question of a chat is used as it is
    full_question = question
    wish = ""
    if history:
        wish = style_wish(question)
        if wish:  # "make it shorter": ask the last question again, in the style they want
            full_question = history[-1][0]
        else:
            rewritten = llm.invoke(REWRITE_PROMPT.format(conversation=format_history(history), question=question))
            full_question = rewritten.content.strip().strip('"') or question

    # find the 4 manual sections closest to the question (searched in the ChromaDB index)
    matches = query_index(full_question, k=4)
    sections = "\n\n".join(f"§{m['section']} {m['title']}\n{m['text']}" for m in matches)

    updates = load_updates()
    if updates:
        sections += f"\n\nUPDATE (overrides the manual where they disagree)\n{updates}"

    prompt = PROMPT.format(sections=sections, question=full_question + wish)
    reply = llm.invoke(prompt)

    # sources and matches are returned too, so app.py can show them under the answer
    sources = [f"§{m['section']} {m['title']}" for m in matches]
    return {"answer": reply.content, "sources": sources, "matches": matches, "full_question": full_question}


# lets you try a question in the terminal; skipped when another file imports answer()
if __name__ == "__main__":
    ques = input("Ask a question about Pulse: ")
    print(answer(ques))

