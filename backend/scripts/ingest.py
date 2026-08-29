#!/usr/bin/env python3
"""Ingest documents from a directory into the FAISS vector store.

Usage:
    python scripts/ingest.py [path/to/documents]
"""
import sys
import os

# Allow running from the backend/ root
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dotenv import load_dotenv
load_dotenv()

from app.services.document_processor import document_processor
from app.core.rag_pipeline import rag_pipeline


def main():
    directory = sys.argv[1] if len(sys.argv) > 1 else "data/documents"
    print(f"Ingesting documents from: {directory}")

    chunks = document_processor.process(directory)
    if not chunks:
        print("No documents found. Place PDF / CSV / HTML / TXT files in the directory.")
        sys.exit(1)

    count = rag_pipeline.add_documents(chunks)
    print(f"Done — {count} chunks indexed into FAISS.")


if __name__ == "__main__":
    main()
