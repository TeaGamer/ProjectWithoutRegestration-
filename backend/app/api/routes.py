import logging
import os
import shutil

from fastapi import APIRouter, HTTPException, UploadFile, File

from app.core.rag_pipeline import rag_pipeline
from app.models.schemas import (
    ChatRequest, ChatResponse,
    IngestRequest, IngestResponse,
    HealthResponse,
)
from app.services.chatbot_service import chatbot_service
from app.services.document_processor import document_processor

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/health", response_model=HealthResponse)
async def health():
    return HealthResponse(
        status="ok",
        vector_store_loaded=rag_pipeline.is_ready,
        model=rag_pipeline.llm.model_name if rag_pipeline.llm else "not loaded",
    )


@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    try:
        return chatbot_service.chat(
            message=request.message,
            session_id=request.session_id,
        )
    except Exception as exc:
        logger.error("Chat error: %s", exc)
        raise HTTPException(status_code=500, detail=str(exc))


@router.post("/ingest", response_model=IngestResponse)
async def ingest(request: IngestRequest):
    try:
        chunks = document_processor.process(request.directory)
        if not chunks:
            raise HTTPException(
                status_code=400,
                detail=f"No supported documents found in: {request.directory}",
            )
        count = rag_pipeline.add_documents(chunks)
        unique_sources = len({c.metadata.get("source", "") for c in chunks})
        return IngestResponse(
            message="Documents ingested successfully.",
            documents_processed=unique_sources,
            chunks_created=count,
        )
    except HTTPException:
        raise
    except Exception as exc:
        logger.error("Ingest error: %s", exc)
        raise HTTPException(status_code=500, detail=str(exc))


@router.post("/upload", response_model=IngestResponse)
async def upload(file: UploadFile = File(...)):
    upload_dir = "data/documents"
    os.makedirs(upload_dir, exist_ok=True)
    file_path = os.path.join(upload_dir, file.filename)

    try:
        with open(file_path, "wb") as f:
            shutil.copyfileobj(file.file, f)

        docs = document_processor.load_file(file_path)
        if not docs:
            raise HTTPException(status_code=400, detail="Could not parse uploaded file.")

        chunks = document_processor.split(docs)
        count = rag_pipeline.add_documents(chunks)
        return IngestResponse(
            message=f"File '{file.filename}' indexed successfully.",
            documents_processed=1,
            chunks_created=count,
        )
    except HTTPException:
        raise
    except Exception as exc:
        logger.error("Upload error: %s", exc)
        raise HTTPException(status_code=500, detail=str(exc))
