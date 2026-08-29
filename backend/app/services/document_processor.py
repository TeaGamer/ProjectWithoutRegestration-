import re
import logging
from pathlib import Path
from typing import List

import pdfplumber
from langchain_core.documents import Document
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_community.document_loaders import (
    CSVLoader,
    UnstructuredHTMLLoader,
    TextLoader,
)

from app.core.config import settings

logger = logging.getLogger(__name__)

_EXT_MAP = {
    ".pdf": "pdf",
    ".csv": "csv",
    ".html": "html",
    ".htm": "html",
    ".txt": "text",
}

_POLISH_DAYS = frozenset({"PONIEDZIAŁEK", "WTOREK", "ŚRODA", "CZWARTEK", "PIĄTEK"})


def _fix_reversed_times(text: str) -> str:
    """Fix time ranges reversed by pdfplumber when reading rotated column-header text."""
    def try_reverse(m: re.Match) -> str:
        s = m.group(0)
        rev = s[::-1]
        if re.match(r"^\d{1,2}[.]\d{2}[-]\d{1,2}[.]\d{2}$", rev):
            return rev
        return s
    return re.sub(r"[\d.]{3,5}-[\d.]{3,5}", try_reverse, text)


def _row_to_text(row: list) -> str:
    return " | ".join(str(c or "").replace("\n", " ").strip() for c in row)


def _extract_schedule_docs(table: list, source: str, page_num: int) -> list[Document]:
    """One Document per day: finds day-name columns, skips header rows, labels content explicitly."""
    if not table:
        return []
    n_cols = max(len(r) for r in table)

    # Find the row that contains Polish day names
    day_row_idx, day_positions = -1, []
    for ri, row in enumerate(table):
        cells = [str(c or "").strip() for c in row]
        hits = [(ci, cells[ci]) for ci in range(len(cells)) if cells[ci] in _POLISH_DAYS]
        if hits:
            day_row_idx, day_positions = ri, hits
            break

    if not day_positions:
        return []

    # Each day occupies columns [day_col … next_day_col-2]; the col just before each day is a time col
    day_content_cols: dict[str, list[int]] = {}
    for k, (dc, day) in enumerate(day_positions):
        end = day_positions[k + 1][0] - 1 if k + 1 < len(day_positions) else n_cols
        day_content_cols[day] = list(range(dc, end))

    # Skip sub-header rows: advance until a time column (day_col-1) has a non-empty value
    time_cols = [dc - 1 for dc, _ in day_positions if dc > 0]
    data_start = day_row_idx + 1
    for ri in range(day_row_idx + 1, len(table)):
        cells = [str(c or "").strip() for c in table[ri]]
        cells += [""] * (n_cols - len(cells))
        if any(cells[tc] for tc in time_cols if tc < len(cells)):
            data_start = ri
            break

    # Accumulate content per day from data rows only
    day_parts: dict[str, list[str]] = {d: [] for d in day_content_cols}
    for row in table[data_start:]:
        cells = [str(c or "").replace("\n", " ").strip() for c in row]
        cells += [""] * (n_cols - len(cells))
        for day, cols in day_content_cols.items():
            for ci in cols:
                if ci < len(cells) and cells[ci]:
                    day_parts[day].append(cells[ci])

    return [
        Document(
            page_content=f"Dzień: {day}\n" + "\n".join(parts),
            metadata={"source": source, "page": page_num, "day": day},
        )
        for day, parts in day_parts.items()
        if parts
    ]


def _load_pdf(file_path: str) -> List[Document]:
    """Extract PDF: schedule tables → one Document per day; other content → plain text."""
    source = Path(file_path).name
    docs = []
    try:
        with pdfplumber.open(file_path) as pdf:
            for page_num, page in enumerate(pdf.pages):
                for table in page.extract_tables():
                    if not table:
                        continue
                    schedule_docs = _extract_schedule_docs(table, source, page_num)
                    if schedule_docs:
                        docs.extend(schedule_docs)
                    else:
                        header = _row_to_text(table[0])
                        for row in table[1:]:
                            cells = [str(c or "").replace("\n", " ").strip() for c in row]
                            if any(cells):
                                content = _fix_reversed_times(f"{header}\n{_row_to_text(row)}")
                                docs.append(Document(
                                    page_content=content,
                                    metadata={"source": source, "page": page_num},
                                ))

                plain = page.extract_text()
                if plain and plain.strip():
                    docs.append(Document(
                        page_content=_fix_reversed_times(plain.strip()),
                        metadata={"source": source, "page": page_num},
                    ))
    except Exception as exc:
        logger.error("Failed to load PDF %s: %s", file_path, exc)
    return docs


class DocumentProcessor:
    def __init__(self):
        self.splitter = RecursiveCharacterTextSplitter(
            chunk_size=settings.chunk_size,
            chunk_overlap=settings.chunk_overlap,
            separators=["\n\n", "\n", ".", " ", ""],
        )

    def load_file(self, file_path: str) -> List[Document]:
        ext = Path(file_path).suffix.lower()
        doc_type = _EXT_MAP.get(ext)
        if doc_type is None:
            logger.warning("Unsupported extension: %s", ext)
            return []

        try:
            if doc_type == "pdf":
                return _load_pdf(file_path)
            elif doc_type == "csv":
                loader = CSVLoader(file_path, encoding="utf-8")
            elif doc_type == "html":
                loader = UnstructuredHTMLLoader(file_path)
            else:
                loader = TextLoader(file_path, encoding="utf-8")

            docs = loader.load()
            for doc in docs:
                doc.metadata.setdefault("source", Path(file_path).name)
            return docs
        except Exception as exc:
            logger.error("Failed to load %s: %s", file_path, exc)
            return []

    def load_directory(self, directory: str) -> List[Document]:
        dir_path = Path(directory)
        if not dir_path.exists():
            logger.warning("Directory not found: %s", directory)
            return []

        docs: List[Document] = []
        for path in dir_path.rglob("*"):
            if path.is_file() and path.suffix.lower() in _EXT_MAP:
                logger.info("Loading %s", path)
                docs.extend(self.load_file(str(path)))

        logger.info("Loaded %d raw documents from %s", len(docs), directory)
        return docs

    def split(self, documents: List[Document]) -> List[Document]:
        chunks = self.splitter.split_documents(documents)
        logger.info("Created %d chunks", len(chunks))
        return chunks

    def process(self, directory: str) -> List[Document]:
        docs = self.load_directory(directory)
        return self.split(docs) if docs else []


document_processor = DocumentProcessor()

