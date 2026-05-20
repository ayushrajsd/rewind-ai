from fastapi import FastAPI, HTTPException, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Optional

from src.api.schemas import (
    IngestTextRequest,
    IngestResponse,
    QueryRequest,
    QueryResponse,
    ListScriptsResponse,
    HealthResponse,
    Source,
)
from src.config import GENERATION_MODEL
from src.ingestion.parser import parse_script_text
from src.ingestion.embedder import embed_texts, embed_query, get_model
from src.retrieval.vector_store import get_vector_store
from src.generation.generator import generate_answer


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Pre-load the embedding model so the first request is not slow
    get_model()
    get_vector_store()
    yield


app = FastAPI(
    title="Rewind AI — Class Revision System",
    description=(
        "RAG-powered assistant that helps Scaler learners revise and recall "
        "concepts from live class scripts."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ------------------------------------------------------------------
# Health
# ------------------------------------------------------------------

@app.get("/health", response_model=HealthResponse, tags=["System"])
def health():
    store = get_vector_store()
    return HealthResponse(
        status="ok",
        total_chunks=store.total_chunks,
        model=GENERATION_MODEL,
    )


# ------------------------------------------------------------------
# Ingestion
# ------------------------------------------------------------------

@app.post("/api/v1/scripts/ingest", response_model=IngestResponse, tags=["Scripts"])
def ingest_text(request: IngestTextRequest):
    """Ingest a class script by posting its text content."""
    return _ingest(request.content, request.source_name or "manual")


@app.post("/api/v1/scripts/upload", response_model=IngestResponse, tags=["Scripts"])
async def upload_file(
    file: UploadFile = File(..., description="Class script (.txt, .md, or .docx)"),
    source_name: Optional[str] = Form(None),
):
    """Ingest a class script by uploading a .txt, .md, or .docx file."""
    filename = file.filename or "upload"
    raw = await file.read()

    if filename.lower().endswith(".docx"):
        try:
            import io
            from docx import Document
            doc = Document(io.BytesIO(raw))
            content = "\n".join(p.text for p in doc.paragraphs)
        except Exception as exc:
            raise HTTPException(status_code=400, detail=f"Could not read .docx file: {exc}")
    else:
        try:
            content = raw.decode("utf-8")
        except UnicodeDecodeError:
            raise HTTPException(status_code=400, detail="File must be a .txt, .md, or .docx file.")

    return _ingest(content, source_name or filename)


def _ingest(content: str, source: str) -> IngestResponse:
    chunks = parse_script_text(content, source=source)
    if not chunks:
        raise HTTPException(
            status_code=422,
            detail="No subsections could be extracted. Check the script format.",
        )

    class_name = chunks[0].metadata["class_name"]
    embeddings = embed_texts([c.content for c in chunks])

    store = get_vector_store()
    added = store.add_chunks(list(zip(chunks, embeddings)))

    return IngestResponse(
        success=True,
        class_name=class_name,
        chunks_added=added,
        total_chunks_in_store=store.total_chunks,
        message=f"Ingested {added} new chunks from '{class_name}' (skipped {len(chunks) - added} duplicates).",
    )


# ------------------------------------------------------------------
# Query
# ------------------------------------------------------------------

@app.post("/api/v1/query", response_model=QueryResponse, tags=["Query"])
def query(request: QueryRequest):
    """Ask a question about concepts from a class script."""
    q_emb = embed_query(request.query)
    store = get_vector_store()

    results = store.search(
        q_emb,
        top_k=request.top_k,
        class_filter=request.class_filter,
    )

    response = generate_answer(
        query=request.query,
        retrieved_chunks=results,
        class_name=request.class_filter,
    )

    return QueryResponse(
        answer=response["answer"],
        sources=[Source(**s) for s in response["sources"]],
        model=response.get("model"),
    )


# ------------------------------------------------------------------
# List scripts
# ------------------------------------------------------------------

@app.get("/api/v1/scripts", response_model=ListScriptsResponse, tags=["Scripts"])
def list_scripts():
    """List all class scripts currently in the vector store."""
    store = get_vector_store()
    return ListScriptsResponse(
        classes=store.list_classes(),
        total_chunks=store.total_chunks,
    )


# ------------------------------------------------------------------
# Serve the built React frontend (production mode)
# Run `npm run build` inside /frontend first.
# ------------------------------------------------------------------
_FRONTEND_DIST = Path(__file__).parent.parent.parent / "frontend" / "dist"

if _FRONTEND_DIST.exists():
    app.mount("/assets", StaticFiles(directory=str(_FRONTEND_DIST / "assets")), name="assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    def serve_frontend(full_path: str):
        index = _FRONTEND_DIST / "index.html"
        return FileResponse(str(index))
