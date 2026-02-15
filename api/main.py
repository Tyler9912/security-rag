"""
api/main.py
-----------
FastAPI server exposing the RAG query endpoint.
Run: uvicorn api.main:app --reload
"""

import os
from dotenv import load_dotenv
import structlog
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from llama_index.core import VectorStoreIndex, StorageContext
from llama_index.core.query_engine import RetrieverQueryEngine
from llama_index.embeddings.openai import OpenAIEmbedding
from llama_index.llms.openai import OpenAI
from llama_index.vector_stores.postgres import PGVectorStore

load_dotenv()
log = structlog.get_logger()

app = FastAPI(
    title="Security RAG API",
    description="Retrieval-Augmented Generation over security knowledge bases",
    version="0.1.0",
)

# ── Startup: connect to vector store ──────────────────────────────────────────

vector_store: PGVectorStore | None = None
query_engine: RetrieverQueryEngine | None = None


@app.on_event("startup")
async def startup():
    global vector_store, query_engine

    vector_store = PGVectorStore.from_params(
        database=os.getenv("POSTGRES_DB"),
        host=os.getenv("POSTGRES_HOST"),
        port=os.getenv("POSTGRES_PORT"),
        user=os.getenv("POSTGRES_USER"),
        password=os.getenv("POSTGRES_PASSWORD"),
        table_name="security_docs",
        embed_dim=1536,
    )

    embed_model = OpenAIEmbedding(
        model="text-embedding-3-small",
        api_key=os.getenv("OPENAI_API_KEY"),
    )

    llm = OpenAI(
        model="gpt-4o",
        api_key=os.getenv("OPENAI_API_KEY"),
        system_prompt=(
            "You are a security engineering assistant. "
            "Answer questions using only the provided context. "
            "If the context doesn't contain enough information, say so. "
            "Never fabricate CVE details, exploit code, or security configurations."
        ),
    )

    storage_ctx = StorageContext.from_defaults(vector_store=vector_store)
    index = VectorStoreIndex.from_vector_store(
        vector_store,
        storage_context=storage_ctx,
        embed_model=embed_model,
    )

    query_engine = index.as_query_engine(
        llm=llm,
        similarity_top_k=5,   # retrieve top 5 chunks before passing to LLM
        streaming=False,
    )

    log.info("api.startup.complete")


# ── Request / Response models ──────────────────────────────────────────────────

class QueryRequest(BaseModel):
    query: str
    user_id: str | None = None          # for audit logging
    doc_type: str | None = None         # optional filter: "cve", "runbook", etc.


class QueryResponse(BaseModel):
    answer: str
    source_nodes: list[dict]


# ── Endpoints ─────────────────────────────────────────────────────────────────

@app.post("/query", response_model=QueryResponse)
async def query(req: QueryRequest):
    if not query_engine:
        raise HTTPException(status_code=503, detail="Query engine not initialized")

    log.info("api.query", user_id=req.user_id, query=req.query[:80])

    response = query_engine.query(req.query)

    # Build source attribution for the response
    sources = [
        {
            "text": node.text[:300],
            "score": round(node.score or 0, 4),
            "source": node.metadata.get("file_path", "unknown"),
        }
        for node in response.source_nodes
    ]

    log.info("api.query.complete", sources_returned=len(sources))

    return QueryResponse(answer=str(response), source_nodes=sources)


@app.get("/health")
async def health():
    return {"status": "ok"}
