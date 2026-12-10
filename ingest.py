"""Split the Pulse manual into one piece per sub-section, and index the pieces in Chroma."""

import argparse
import io
import random
import re
import sys
from collections import Counter
from pathlib import Path

DEFAULT_PATH = Path(__file__).parent / "data" / "manual.md"
# "## 8.3 Logging a Break" -> number "8.3", title "Logging a Break" ("8." also works)

NUMBERED = re.compile(r"^#{1,6}\s+(\d+(?:\.\d+)*)\.?\s+(.*?)\s*$")
# any Markdown heading below the title level, numbered or not

ANY_HEADING = re.compile(r"^#{2,6}\s+\S")
# a numbered line that is not a Markdown heading, e.g. "4.10 Changing Status"

PLAIN_NUMBERED = re.compile(r"^\d+\.\d+\s+\S")
# a top-level numbered heading, e.g. "## 8. The Reviewer Workflow"
TOP_LEVEL = re.compile(r"^#{1,6}\s+\d+\.?\s")


# Reads the manual file and returns its lines.
def read_lines(path):
    """Read the file as UTF-8 and return its lines, each keeping its newline."""
    with open(path, encoding="utf-8") as f:
        return f.readlines()


# Checks if a line is a numbered heading and returns its number and title.
def parse_heading(line):
    """Return (number, title) if the line is a numbered Markdown heading, else None."""
    m = NUMBERED.match(line)
    return (m[1], m[2]) if m else None


# Splits the manual into one piece per numbered heading.
def split_manual(path):
    """Split the manual into pieces: {'section', 'title', 'text'} per sub-section.

    Every numbered heading (8. or 8.3) starts a piece, so a top-level heading
    keeps its intro text instead of joining the previous piece.
    Everything before the first piece goes into 'intro'. No line is dropped.
    """
    lines = read_lines(path)
    pieces = [{"section": "intro", "title": "(front matter)", "text": ""}]
    for line in lines:
        h = parse_heading(line)
        if h:
            pieces.append({"section": h[0], "title": h[1], "text": ""})
        pieces[-1]["text"] += line
    return pieces


# Returns a piece's text without its heading line.
def piece_body(piece):
    """Return the piece's text without its heading line (the intro has none)."""
    if piece["section"] == "intro":
        return piece["text"]
    return piece["text"].partition("\n")[2]


# Checks the split and returns warnings (empty, duplicate, cut tables, odd headings, lost lines).
def find_warnings(pieces, lines):
    """Return a list of warning strings about the split."""
    warnings = []
    for p in pieces:
        top_level = p["section"] != "intro" and "." not in p["section"]
        if not top_level and not piece_body(p).strip():  # heading-only top-level pieces are fine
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
    kept = Counter(l for p in pieces for l in io.StringIO(p["text"]).readlines())
    for line, n in (Counter(lines) - kept).items():
        warnings.append(f"line missing from output ({n}x): {line.rstrip()!r}")
    return warnings


#ChromaDB setup 


CHROMA_DIR = Path(__file__).parent / "chroma"
COLLECTION = "manual"
EMBED_MODEL = "nomic-embed-text"
MIN_BODY_CHARS = 40


# Opens the persistent Chroma client and the embedding model.
def open_store(persist_dir):
    """Return (chromadb client, OllamaEmbeddings) for the given folder."""
    import chromadb
    from langchain_ollama import OllamaEmbeddings

    client = chromadb.PersistentClient(path=str(persist_dir))
    return client, OllamaEmbeddings(model=EMBED_MODEL)


# Splits the manual, embeds the useful pieces and stores them in Chroma.
def build_index(path, persist_dir=CHROMA_DIR):
    """Rebuild the Chroma collection from the manual. Returns the number of pieces stored.

    The embedded text is "§{section} {title}\\n" + text; the stored document is the
    original piece text. Any existing collection is deleted first, so reruns never duplicate.
    """
    import chromadb.errors

    kept = []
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

    to_embed = [f"§{p['section']} {p['title']}\n" + p["text"] for p in kept]
    collection.add(
        ids=[f"{i:04d}-{p['section']}" for i, p in enumerate(kept)],
        embeddings=embeddings.embed_documents(to_embed),
        documents=[p["text"] for p in kept],
        metadatas=[{"section": str(p["section"]), "title": str(p["title"])} for p in kept],
    )
    print(f"stored: {collection.count()} pieces in {persist_dir}")
    return collection.count()


# Runs a similarity search and returns the top matches (no chat model involved).
def query_index(text, *, k=4, persist_dir=CHROMA_DIR):
    """Return the top k matches for the query as dicts with section, title and text.

    k and persist_dir are keyword-only, so query_index(q, 4) cannot pass 4 as the folder.
    """
    import chromadb.errors
    from langchain_chroma import Chroma

    missing = "The search index is missing. Run: python ingest.py --build"
    if not Path(persist_dir).is_dir():  # don't let PersistentClient create an empty folder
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


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")  # the Windows console defaults to cp1252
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
