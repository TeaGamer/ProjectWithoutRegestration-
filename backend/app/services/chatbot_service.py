import uuid
import logging
from typing import Optional

from app.core.rag_pipeline import rag_pipeline
from app.models.schemas import ChatResponse, Source

logger = logging.getLogger(__name__)


class ChatbotService:
    def chat(self, message: str, session_id: Optional[str] = None) -> ChatResponse:
        if not session_id:
            session_id = str(uuid.uuid4())

        answer, source_docs = rag_pipeline.query(message, session_id)

        seen: set[str] = set()
        sources: list[Source] = []
        for doc in source_docs:
            key = f"{doc.metadata.get('source')}:{doc.page_content[:50]}"
            if key not in seen:
                seen.add(key)
                sources.append(Source(
                    content=doc.page_content[:200].strip(),
                    source=doc.metadata.get("source", "unknown"),
                    page=doc.metadata.get("page"),
                ))

        return ChatResponse(answer=answer, sources=sources, session_id=session_id)


chatbot_service = ChatbotService()
