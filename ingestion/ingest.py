"""
ingestion/ingest.py
-------------------
Ingestion pipeline for security documents.
Run: python -m ingestion.ingest --path ./data/raw
"""

import os
import sys
import argparse
import structlog
from pathlib import Path
from dotenv import load_dotenv

from llama_index.core import SimpleDirectoryReader, VectorStoreIndex, StorageContext
from llama_index.core.node_parser import SentenceSplitter
from llama_index.embeddings.openai import OpenAIEmbedding
from llama_index.vector_stores.postgres import PGVectorStore

from ingestion.secret_scanner import scan_text_for_secrets

load_dotenv()
log = structlog.get_logger()

# ── Config ─────────────────────────────────────────────────────────────────────

POSTGRES_URL = (
    f"postgresql+psycopg2://{os.getenv('POSTGRES_USER')}:{os.getenv('POSTGRES_PASSWORD')}"
    f"@{os.getenv('POSTGRES_HOST')}:{os.getenv('POSTGRES_PORT')}/{os.getenv('POSTGRES_DB')}"
)

EMBED_MODEL = OpenAIEmbedding(
    model="text-embedding-3-small",   # 1536-dim, fast and cheap
    api_key=os.getenv("OPENAI_API_KEY"),
)

SPLITTER = SentenceSplitter(
    chunk_size=512,
    chunk_overlap=64,   # overlap preserves context across chunk boundaries
)


# ── Vector Store ───────────────────────────────────────────────────────────────

def get_vector_store() -> PGVectorStore:
    return PGVectorStore.from_params(
        database=os.getenv("POSTGRES_DB"),
        host=os.getenv("POSTGRES_HOST"),
        port=os.getenv("POSTGRES_PORT"),
        user=os.getenv("POSTGRES_USER"),
        password=os.getenv("POSTGRES_PASSWORD"),
        table_name="security_docs",
        embed_dim=1536,
    )


# ── Ingestion ──────────────────────────────────────────────────────────────────

def ingest_directory(path: str) -> None:
    """Load all documents in a directory, scan for secrets, then embed and store."""
    log.info("ingestion.start", path=path)

    documents = SimpleDirectoryReader(path, recursive=True).load_data()
    log.info("ingestion.loaded", count=len(documents))

    # Security check: scan every document for secrets/PII before indexing
    clean_docs = []
    for doc in documents:
        findings = scan_text_for_secrets(doc.text)
        if findings:
            log.warning(
                "ingestion.secret_detected",
                source=doc.metadata.get("file_path"),
                findings=findings,
            )
            # Skip documents with exposed secrets — don't index them
            continue
        clean_docs.append(doc)

    log.info("ingestion.after_scan", clean=len(clean_docs), skipped=len(documents) - len(clean_docs))

    vector_store = get_vector_store()
    storage_ctx = StorageContext.from_defaults(vector_store=vector_store)

    VectorStoreIndex.from_documents(
        clean_docs,
        storage_context=storage_ctx,
        embed_model=EMBED_MODEL,
        transformations=[SPLITTER],
        show_progress=True,
    )

    log.info("ingestion.complete", indexed=len(clean_docs))


# ── CLI ────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Ingest security documents into pgvector")
    parser.add_argument("--path", default="./data/raw", help="Directory of documents to ingest")
    args = parser.parse_args()
    ingest_directory(args.path)
