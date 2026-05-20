# Rewind — Your live class, on demand

Upload a class script and ask anything — get answers grounded in exactly what the instructor taught.

**Example questions learners ask:**
- "Explain position relative the way it was explained in class"
- "I didn't get the Flexbox demo — walk me through it"
- "What's the difference between fixed and sticky positioning?"
- "Summarise today's class in 3 key points"

---

## How it works

```
Class Script (.txt)
       │
       ▼
  Parser  ──► Subsection chunks (with section context)
       │
       ▼
  Embedder   (all-MiniLM-L6-v2, runs locally)
       │
       ▼
  FAISS Vector Store  ◄──── learner query embedding
       │                            ▲
       ▼                            │
  Top-K relevant chunks      React frontend
       │
       ▼
  Claude Haiku (Anthropic API)
       │
       ▼
  Answer grounded in class material + source references
```

**Chunking strategy:** each numbered subsection (e.g. `3.4 Absolute...`) becomes one chunk, prefixed with the class name and section title so it's self-contained when retrieved.

---

## Quick start

### 1. Install backend dependencies

```bash
pip install -r requirements.txt
```

### 2. Set your Anthropic API key

```bash
cp .env.example .env
# edit .env → add your ANTHROPIC_API_KEY
```

### 3. Build the frontend

```bash
cd frontend
npm install
npm run build
cd ..
```

### 4. Start the server

```bash
uvicorn src.api.main:app --reload --port 8000
```

Open `http://localhost:8000` — the UI is served directly by FastAPI.

> **For frontend development** (hot reload):
> ```bash
> # Terminal 1 — backend
> uvicorn src.api.main:app --reload --port 8000
>
> # Terminal 2 — frontend dev server (proxies API calls to :8000)
> cd frontend && npm run dev
> ```
> Then open `http://localhost:5173`

---

## Using the web UI

1. **Add a class script** — drag & drop a `.txt` file or paste the script text
2. **Pick a nudge** — click a suggestion chip to see what you can ask
3. **Type your own question** — be specific: "Explain the discount-badge absolute positioning example"
4. **See sources** — expand the sources panel to see exactly which section of the script the answer came from

---

## CLI tools (optional)

```bash
# Ingest without the web UI
python scripts/ingest_script.py path/to/class4.txt

# Interactive question loop in the terminal
python scripts/query_cli.py
python scripts/query_cli.py "Explain position sticky" --class "Class 4"
```

---

## Project structure

```
rewind-ai/
├── frontend/               React + Vite web app
│   ├── src/
│   │   ├── App.jsx
│   │   ├── api.js          API client (fetch wrappers)
│   │   └── components/
│   │       ├── Header.jsx
│   │       ├── UploadPanel.jsx
│   │       └── QueryPanel.jsx
│   └── dist/               Built output (served by FastAPI)
│
├── src/                    Python backend
│   ├── api/main.py         FastAPI app + static file serving
│   ├── ingestion/
│   │   ├── parser.py       Script → subsection chunks
│   │   └── embedder.py     sentence-transformers embeddings
│   ├── retrieval/
│   │   └── vector_store.py FAISS index + JSON metadata
│   └── generation/
│       └── generator.py    Claude API with prompt caching
│
├── scripts/
│   ├── ingest_script.py    CLI: ingest a script file
│   └── query_cli.py        CLI: interactive question loop
│
├── data/
│   ├── scripts/            Raw script files (gitignored)
│   └── vectorstore/        FAISS index + metadata (gitignored)
│
├── requirements.txt
└── .env.example
```

---

## Configuration

| Variable | Default | Description |
|---|---|---|
| `ANTHROPIC_API_KEY` | — | Required |
| `GENERATION_MODEL` | `claude-haiku-4-5-20251001` | Swap to `claude-sonnet-4-6` for better quality |
| `EMBEDDING_MODEL` | `all-MiniLM-L6-v2` | Local embedding model |
| `TOP_K` | `5` | Script chunks retrieved per query |
| `MIN_SCORE` | `0.25` | Minimum cosine similarity to include a chunk |

> Changing `EMBEDDING_MODEL` requires deleting `data/vectorstore/` and re-ingesting all scripts.

---

## Script format

The parser expects a plain-text script with:
- A title on the first non-empty line (e.g. `Class 4 - Layout Systems`)
- Section headers like `Section 3 - Positioning`
- Numbered subsections like `3.4 Absolute - Place Precisely Inside a Container`

Each subsection becomes one retrieval chunk. Everything else (code blocks, MCQs, instructor notes) is included in the chunk content.
