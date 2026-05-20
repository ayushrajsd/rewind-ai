# Rewind AI — Class Revision System

A RAG (Retrieval-Augmented Generation) system that lets Scaler learners ask questions grounded in the exact class script the instructor followed.

**Example queries a learner can ask:**
- "Explain the position relative concept covered in class today"
- "I did not understand why the discount badge jumped to the corner of the screen"
- "What is the difference between fixed and sticky positioning?"
- "Show me the Flexbox centering pattern from class"

---

## How it works

```
Class Script (.txt)
       │
       ▼
 Parser  ──► Chunks (subsection-level)
       │
       ▼
 Embedder (all-MiniLM-L6-v2)
       │
       ▼
 FAISS Vector Store  ◄──── query embedding
       │                         ▲
       │                         │
       ▼                    Learner Query
 Top-K Relevant Chunks
       │
       ▼
 Claude (claude-haiku-4-5)
       │
       ▼
 Answer grounded in class material
```

**Chunking strategy:** each numbered subsection in the script (e.g. `3.4 Absolute — Place Precisely...`) becomes one chunk, prefixed with the class name and section title so every chunk is self-contained for retrieval.

---

## Quick start

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Set your Anthropic API key

```bash
cp .env.example .env
# edit .env and add your ANTHROPIC_API_KEY
```

### 3. Ingest a class script

```bash
python scripts/ingest_script.py path/to/class4_script.txt
```

The script must be a plain-text file structured like a Scaler class script — with a title on the first line and numbered subsections (`1.1 Title`, `2.3 Title`, etc.).

### 4. Ask questions (CLI)

```bash
# Interactive mode
python scripts/query_cli.py

# Single question
python scripts/query_cli.py "Explain position relative in CSS"

# Filter to a specific class
python scripts/query_cli.py "What is sticky positioning?" --class "Class 4"
```

### 5. Run the REST API

```bash
uvicorn src.api.main:app --reload --port 8000
```

Then visit `http://localhost:8000/docs` for the interactive Swagger UI.

---

## API reference

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/health` | Health check + stats |
| POST | `/api/v1/scripts/ingest` | Ingest script via JSON body |
| POST | `/api/v1/scripts/upload` | Ingest script via file upload |
| GET | `/api/v1/scripts` | List all ingested classes |
| POST | `/api/v1/query` | Ask a question |

### Ingest via JSON body

```bash
curl -X POST http://localhost:8000/api/v1/scripts/ingest \
  -H "Content-Type: application/json" \
  -d '{"content": "<full script text>", "source_name": "class4"}'
```

### Ask a question

```bash
curl -X POST http://localhost:8000/api/v1/query \
  -H "Content-Type: application/json" \
  -d '{"query": "Explain position relative", "class_filter": "Class 4", "top_k": 5}'
```

---

## Project structure

```
rewind-ai/
├── src/
│   ├── config.py                  # Env vars and paths
│   ├── ingestion/
│   │   ├── parser.py              # Split script → Chunks
│   │   └── embedder.py            # sentence-transformers embeddings
│   ├── retrieval/
│   │   └── vector_store.py        # FAISS index + metadata
│   ├── generation/
│   │   └── generator.py           # Claude API with prompt caching
│   └── api/
│       ├── main.py                # FastAPI app
│       └── schemas.py             # Pydantic models
├── scripts/
│   ├── ingest_script.py           # CLI: ingest a script file
│   └── query_cli.py               # CLI: ask questions interactively
├── data/
│   ├── scripts/                   # Store raw script files here (gitignored)
│   └── vectorstore/               # FAISS index + metadata JSON (gitignored)
├── requirements.txt
└── .env.example
```

---

## Configuration

| Variable | Default | Description |
|----------|---------|-------------|
| `ANTHROPIC_API_KEY` | — | Required |
| `GENERATION_MODEL` | `claude-haiku-4-5-20251001` | Claude model for answers |
| `EMBEDDING_MODEL` | `all-MiniLM-L6-v2` | Sentence-transformers model |
| `TOP_K` | `5` | Chunks retrieved per query |
| `MIN_SCORE` | `0.25` | Minimum cosine similarity to include a chunk |

> **Changing the embedding model** requires deleting `data/vectorstore/` and re-ingesting all scripts, since the vector dimensions will change.

---

## Adding a new class script

1. Save the script as a `.txt` file (UTF-8)
2. Make sure it has a title on line 1 and numbered subsections (e.g. `2.3 Inline Elements`)
3. Run `python scripts/ingest_script.py path/to/file.txt`
4. Duplicate chunks are automatically skipped on re-ingest

---

## Cost note

Answers use **Claude Haiku** by default — fast and very cost-effective (~$0.25 / 1M input tokens). The system prompt is marked for **prompt caching** so repeated queries share the cached prompt and incur lower token costs. Upgrade to `claude-sonnet-4-6` via the `GENERATION_MODEL` env var for higher-quality answers.
