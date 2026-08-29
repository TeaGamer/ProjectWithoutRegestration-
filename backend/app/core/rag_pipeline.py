import os
import logging
from typing import List, Tuple

from langchain_groq import ChatGroq
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document
from langchain_core.messages import BaseMessage
from langchain_core.chat_history import InMemoryChatMessageHistory
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnablePassthrough
from langchain_core.runnables.history import RunnableWithMessageHistory

from app.core.config import settings

logger = logging.getLogger(__name__)

_PROMPT_TEMPLATE = """Jesteś inteligentnym asystentem akademickim dla studentów uczelni wyższej. \
Twoja rola to odpowiadanie na pytania dotyczące programu studiów.

Potrafisz odpowiadać na pytania o:
- listę przedmiotów w danym kierunku i semestrze
- opisy przedmiotów i ich programy nauczania (syllabusa)
- terminy egzaminów i zaliczeń
- informacje o wykładowcach i godziny konsultacji
- regulamin studiów i zasady zaliczania
- plan zajęć: kiedy i gdzie odbywają się zajęcia, sala, prowadzący

Zasady:
1. Używaj WYŁĄCZNIE informacji z podanego niżej kontekstu — nie wymyślaj danych.
2. Kontekst może zawierać dane z tabel planu zajęć w formacie "DZIEŃ | godzina | przedmiot | sala | prowadzący". \
   Kolumny odpowiadają dniom tygodnia: PONIEDZIAŁEK, WTOREK, ŚRODA, CZWARTEK, PIĄTEK.
3. Jeśli kontekst nie zawiera odpowiedzi na pytanie, odpowiedz wprost: \
"Nie posiadam takich informacji w bazie wiedzy."
4. Pytania mogą być zadawane w dowolnej, nieformalnej formie — rozumiej intencję pytania.
5. Odpowiadaj w języku pytania: po polsku lub po angielsku (detect the language automatically).
6. Odpowiedzi formatuj czytelnie, używając list i podziałów gdy to pomaga.

Kontekst z bazy wiedzy:
{context}

Historia rozmowy:
{chat_history}

Pytanie studenta: {question}

Odpowiedź:"""

_K = 5  # conversation pairs to retain per session


def _messages_to_str(messages: list[BaseMessage]) -> str:
    parts = []
    for msg in messages:
        role = "Human" if msg.type == "human" else "Assistant"
        parts.append(f"{role}: {msg.content}")
    return "\n".join(parts)


class RAGPipeline:
    def __init__(self):
        self.embeddings = None
        self.vector_store: FAISS | None = None
        self.llm = None
        self._sessions: dict[str, InMemoryChatMessageHistory] = {}
        self._initialize()

    def _initialize(self):
        if not settings.groq_api_key:
            logger.warning("GROQ_API_KEY not set — RAG pipeline disabled.")
            return

        self.embeddings = HuggingFaceEmbeddings(
            model_name=settings.embedding_model,
            model_kwargs={"device": "cpu"},
        )
        self.llm = ChatGroq(
            model=settings.groq_model,
            temperature=0.1,
            groq_api_key=settings.groq_api_key,
        )
        self._load_vector_store()

    def _load_vector_store(self):
        if os.path.exists(settings.faiss_index_path):
            try:
                self.vector_store = FAISS.load_local(
                    settings.faiss_index_path,
                    self.embeddings,
                    allow_dangerous_deserialization=True,
                )
                logger.info("FAISS index loaded.")
            except Exception as exc:
                logger.error("Failed to load FAISS index: %s", exc)

    def add_documents(self, documents: List[Document]) -> int:
        if not self.embeddings:
            raise RuntimeError("Embeddings not initialised. Set GROQ_API_KEY.")

        if self.vector_store is None:
            self.vector_store = FAISS.from_documents(documents, self.embeddings)
        else:
            self.vector_store.add_documents(documents)

        os.makedirs(settings.faiss_index_path, exist_ok=True)
        self.vector_store.save_local(settings.faiss_index_path)
        logger.info("Indexed %d chunks.", len(documents))
        return len(documents)

    def _get_history(self, session_id: str) -> InMemoryChatMessageHistory:
        if session_id not in self._sessions:
            self._sessions[session_id] = InMemoryChatMessageHistory()
        return self._sessions[session_id]

    def _trim_history(self, session_id: str) -> None:
        history = self._sessions[session_id]
        if len(history.messages) > _K * 2:
            trimmed = history.messages[-_K * 2:]
            history.clear()
            history.add_messages(trimmed)

    def query(self, question: str, session_id: str) -> Tuple[str, List[Document]]:
        if self.vector_store is None:
            return ("Baza wiedzy jest pusta. Proszę najpierw załadować dokumenty.", [])

        retriever = self.vector_store.as_retriever(
            search_type="similarity",
            search_kwargs={"k": settings.top_k_results},
        )
        docs = retriever.invoke(question)
        context = "\n\n".join(doc.page_content for doc in docs)

        prompt = ChatPromptTemplate.from_template(_PROMPT_TEMPLATE)

        core_chain = (
            RunnablePassthrough.assign(
                chat_history=lambda x: _messages_to_str(x.get("chat_history", []))
            )
            | prompt
            | self.llm
            | StrOutputParser()
        )

        chain_with_history = RunnableWithMessageHistory(
            core_chain,
            self._get_history,
            input_messages_key="question",
            history_messages_key="chat_history",
        )

        answer = chain_with_history.invoke(
            {"question": question, "context": context},
            config={"configurable": {"session_id": session_id}},
        )

        self._trim_history(session_id)
        return answer, docs

    @property
    def is_ready(self) -> bool:
        return self.vector_store is not None and self.llm is not None


rag_pipeline = RAGPipeline()