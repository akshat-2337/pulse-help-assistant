# Pulse Help Assistant

> **Draft:** setup steps are placeholders and may change.

A local, retrieval-based help assistant that answers questions about Pulse using its user manual.

## Setup

1. Create a virtual environment: `python -m venv .venv` and activate it.
2. Install dependencies: `pip install -r requirements.txt`
3. Pull the Ollama models:
   - `ollama pull qwen2.5:7b`
   - `ollama pull nomic-embed-text`
4. Start the chat page: `streamlit run app.py`
