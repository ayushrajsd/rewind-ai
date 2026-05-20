from pydantic import BaseModel, Field
from typing import List, Optional


class IngestTextRequest(BaseModel):
    content: str = Field(..., description="Full text of the class script")
    source_name: Optional[str] = Field(None, description="Label for this script (e.g. filename)")


class IngestResponse(BaseModel):
    success: bool
    class_name: str
    chunks_added: int
    total_chunks_in_store: int
    message: str


class QueryRequest(BaseModel):
    query: str = Field(..., description="Learner's question")
    class_filter: Optional[str] = Field(
        None, description="Filter results to a specific class (partial name match)"
    )
    top_k: int = Field(5, ge=1, le=20, description="Number of script excerpts to retrieve")


class Source(BaseModel):
    chunk_id: str
    class_name: Optional[str]
    section: Optional[str]
    section_title: Optional[str]
    relevance_score: float


class QueryResponse(BaseModel):
    answer: str
    sources: List[Source]
    model: Optional[str] = None


class ListScriptsResponse(BaseModel):
    classes: List[str]
    total_chunks: int


class HealthResponse(BaseModel):
    status: str
    total_chunks: int
    model: str
