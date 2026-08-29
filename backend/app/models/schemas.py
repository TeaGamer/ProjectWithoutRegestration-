from pydantic import BaseModel, Field
from typing import Optional, List


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)
    session_id: Optional[str] = None
    language: str = Field(default="pl", pattern="^(pl|en)$")


class Source(BaseModel):
    content: str
    source: str
    page: Optional[int] = None


class ChatResponse(BaseModel):
    answer: str
    sources: List[Source] = []
    session_id: str


class IngestRequest(BaseModel):
    directory: str = Field(default="data/documents")


class IngestResponse(BaseModel):
    message: str
    documents_processed: int
    chunks_created: int


class HealthResponse(BaseModel):
    status: str
    vector_store_loaded: bool
    model: str
