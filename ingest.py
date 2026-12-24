"""Prepares the Pulse manual for search.

It splits the manual into one piece per numbered section, stores the pieces in a ChromaDB index,
and finds the pieces closest to a question.

Run from pulse-help/:
    python ingest.py            split the manual and print a report with any warnings
    python ingest.py --build    rebuild the search index in chroma/
    python ingest.py --query "how do I log a break?"    show the top 4 matching sections
"""

import argparse
import io
import random
import re
import sys
from collections import Counter
from pathlib import Path

DEFAULT_PATH = Path(__file__).parent / "data" / "manual.md"

# a numbered heading: "## 8.3 Logging a Break" gives number "8.3" and title "Logging a Break"
NUMBERED = re.compile(r"^#{1,6}\s+(\d+(?:\.\d+)*)\.?\s+(.*?)\s*$")
# any heading below the page title, numbered or not
ANY_HEADING = re.compile(r"^#{2,6}\s+\S")
# a numbered line missing the "#", such as "4.10 Changing Status"
PLAIN_NUMBERED = re.compile(r"^\d+\.\d+\s+\S")
# a top-level numbered heading, such as "## 8. The Reviewer Workflow"
TOP_LEVEL = re.compile(r"^#{1,6}\s+\d+\.?\s")


def read_lines(path):
    """Read the manual and return its lines."""
    with open(path, encoding="utf-8") as f:
        return f.readlines()


def parse_heading(line):
    """Return (number, title) if the line is a numbered heading, otherwise None."""
    m = NUMBERED.match(line)
    return (m[1], m[2]) if m else None


def split_manual(path):
    """Split the manual into pieces, one per numbered heading, each with its section, title and text.

    Text before the first heading goes into an 'intro' piece, so no line is lost.
    """
    lines = read_lines(path)
    pieces = [{"section": "intro", "title": "(front matter)", "text": ""}]
    for line in lines:
        h = parse_heading(line)
        if h:
            pieces.append({"section": h[0], "title": h[1], "text": ""})
        pieces[-1]["text"] += line
    return pieces


def piece_body(piece):
    """Return a piece's text without its heading line (the intro piece has no heading)."""
    if piece["section"] == "intro":
        return piece["text"]
    return piece["text"].partition("\n")[2]


def find_warnings(pieces, lines):
    """Check the split and return warnings: empty or duplicate sections, cut tables, odd headings, lost lines."""
    warnings = []
    for p in pieces:
        top_level = p["section"] != "intro" and "." not in p["section"]
        if not top_level and not piece_body(p).strip():  # a top-level heading may have no text of its own
            warnings.append(f"empty body: {p['section']} {p['title']}")
        for line in io.StringIO(p["text"]).readlines()[1:]:
            if TOP_LEVEL.match(line):
                warnings.append(f"top-level heading not at the start of a piece ({p['section']}): {line.rstrip()!r}")
    for section, n in Counter(p["section"] for p in pieces).items():
        if n > 1:
            warnings.append(f"duplicate section number: {section} ({n} pieces)")
    for a, b in zip(pieces, pieces[1:]):
        if a["text"].rstrip().rpartition("\n")[2].startswith("|") and b["text"].startswith("|"):
            warnings.append(f"table cut off between {a['section']} and {b['section']}")
    for line in lines:
        if ANY_HEADING.match(line) and not NUMBERED.match(line):
            warnings.append(f"unnumbered heading kept in current piece: {line.rstrip()!r}")
        elif PLAIN_NUMBERED.match(line):
            warnings.append(f"numbered line without '#', not split: {line.rstrip()!r}")
    # every line of the manual must appear in some piece
    kept = Counter(l for p in pieces for l in io.StringIO(p["text"]).readlines())
    for line, n in (Counter(lines) - kept).items():
        warnings.append(f"line missing from output ({n}x): {line.rstrip()!r}")
    return warnings


# ---- ChromaDB search index ----

CHROMA_DIR = Path(__file__).parent / "chroma"  # folder where the index is saved
COLLECTION = "manual"  # name of the collection inside Chroma
EMBED_MODEL = "nomic-embed-text"  # Ollama model that turns text into numbers for searching
MIN_BODY_CHARS = 40  # pieces with less text than this are left out of the index


def open_store(persist_dir):
    """Open the saved Chroma database and the embedding model; return both."""
    import chromadb
    from langchain_ollama import OllamaEmbeddings

    client = chromadb.PersistentClient(path=str(persist_dir))
    return client, OllamaEmbeddings(model=EMBED_MODEL)


def build_index(path, persist_dir=CHROMA_DIR):
    """Split the manual, embed each piece and store it in Chroma; return how many pieces were stored.

    The old index is deleted first, so running this again never creates duplicates.
    """
    import chromadb.errors

    kept = []  # pieces that have enough text to be useful
    for p in split_manual(path):
        if p["section"] == "intro":
            print(f"dropped: intro | {p['title']}")
        elif len(piece_body(p).strip()) < MIN_BODY_CHARS:
            print(f"dropped: {p['section']} | {p['title']}")
        else:
            kept.append(p)

    client, embeddings = open_store(persist_dir)
    try:
        client.delete_collection(COLLECTION)
    except chromadb.errors.NotFoundError:
        pass
    collection = client.create_collection(COLLECTION)

    # the section number and title are added to the text being embedded, so searches can match them too
    to_embed = [f"§{p['section']} {p['title']}\n" + p["text"] for p in kept]
    collection.add(
        ids=[f"{i:04d}-{p['section']}" for i, p in enumerate(kept)],
        embeddings=embeddings.embed_documents(to_embed),
        documents=[p["text"] for p in kept],
        metadatas=[{"section": str(p["section"]), "title": str(p["title"])} for p in kept],
    )
    print(f"stored: {collection.count()} pieces in {persist_dir}")
    return collection.count()


def query_index(text, *, k=4, persist_dir=CHROMA_DIR):
    """Search the index and return the k closest pieces as dicts with section, title and text.

    The chat model is not used here, only the search.
    """
    import chromadb.errors
    from langchain_chroma import Chroma

    missing = "The search index is missing. Run: python ingest.py --build"
    if not Path(persist_dir).is_dir():  # stop here, otherwise Chroma would create an empty folder
        raise RuntimeError(missing)
    client, embeddings = open_store(persist_dir)
    try:
        store = Chroma(
            client=client,
            collection_name=COLLECTION,
            embedding_function=embeddings,
            create_collection_if_not_exists=False,
        )
    except chromadb.errors.NotFoundError:
        raise RuntimeError(missing) from None
    docs = store.similarity_search(text, k=k)
    return [
        {
            "section": doc.metadata["section"],
            "title": doc.metadata["title"],
            "text": doc.page_content,
        }
        for doc in docs
    ]


# command-line use: build the index, run a test query, or print the split report
if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")  # so special characters print on the Windows console
    parser = argparse.ArgumentParser(description="Split the manual and print a report.")
    parser.add_argument("--seed", type=int, default=42, help="seed for the random sample")
    parser.add_argument("--path", default=DEFAULT_PATH, help="manual file (default: data/manual.md)")
    parser.add_argument("--build", action="store_true", help="rebuild the Chroma index in chroma/")
    parser.add_argument("--query", metavar="TEXT", help="print the top 4 matches from the index")
    args = parser.parse_args()

    if args.build:
        build_index(args.path, CHROMA_DIR)
    if args.query:
        results = query_index(args.query, persist_dir=CHROMA_DIR)
        print(f"query: {args.query}")
        for r in results:
            print(f"{r['section']} | {r['title']}")
    if args.build or args.query:
        sys.exit(0)

    # default mode: list every piece, show 10 random ones to check by eye, then print any warnings
    pieces = split_manual(args.path)
    print(f"Pieces: {len(pieces)}\n")
    print(f"{'section':<8} {'title':<45} {'chars':>6}")
    for p in pieces:
        print(f"{p['section']:<8} {p['title'][:45]:<45} {len(p['text']):>6}")

    sample = random.Random(args.seed).sample(pieces, min(10, len(pieces)))
    print(f"\n--- 10 random pieces (seed {args.seed}) ---")
    for p in sample:
        print(f"\n===== {p['section']} | {p['title']} =====\n{p['text']}")

    print("\n--- Warnings ---")
    warnings = find_warnings(pieces, read_lines(args.path))
    print("\n".join(f"WARNING: {w}" for w in warnings) or "none")
