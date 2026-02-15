# 🔐 Security Engineering RAG — MVP

A minimal RAG system for security knowledge bases: CVEs, runbooks, threat intel, and compliance docs.

## Stack
| Layer | Technology |
|-------|-----------|
| Vector Store | PostgreSQL + pgvector |
| Embeddings | OpenAI `text-embedding-3-small` |
| LLM | GPT-4o (or Claude via `ANTHROPIC_API_KEY`) |
| Orchestration | LlamaIndex |
| API | FastAPI |
| Secret Scanning | Presidio + regex |

## Prerequisites
- Python 3.11+
- Docker + Docker Compose
- OpenAI API key

## Quick Start

```bash
# 1. Clone / enter the project
cd security-rag

# 2. Run setup (creates .env, venv, installs deps, starts DB)
chmod +x setup.sh && ./setup.sh

# 3. Edit .env with your API key
nano .env   # set OPENAI_API_KEY=sk-...

# 4. Re-run setup to complete
./setup.sh

# 5. Add your security documents
cp your-runbooks/*.md data/raw/
cp your-cve-reports/*.pdf data/raw/

# 6. Ingest documents
source .venv/bin/activate
python -m ingestion.ingest --path ./data/raw

# 7. Start the API
uvicorn api.main:app --reload
```

## Querying

```bash
# Basic query
curl -X POST http://localhost:8000/query \
  -H "Content-Type: application/json" \
  -d '{"query": "What CVEs affect our Kubernetes version?", "user_id": "analyst-1"}'

# Health check
curl http://localhost:8000/health
```

## Project Structure

```
security-rag/
├── api/
│   └── main.py              # FastAPI app + query endpoint
├── ingestion/
│   ├── ingest.py            # Document ingestion pipeline
│   └── secret_scanner.py    # PII/secret detection before indexing
├── data/
│   ├── raw/                 # Drop your docs here
│   └── processed/           # Post-processing staging
├── scripts/
│   └── init_db.sql          # pgvector schema setup
├── docker-compose.yml       # PostgreSQL + pgvector
├── requirements.txt
├── setup.sh                 # One-shot bootstrap
└── .env.example
```

## Security Notes
- Documents containing secrets, API keys, or high-confidence PII are **rejected at ingestion** and logged
- Every query is written to `query_audit` table for forensics
- Secrets are never stored or logged in full — only truncated prefixes

## Next Steps (when ready to scale)
- Add hybrid search (BM25 + vector) via `llama-index-retrievers-bm25`
- Add Cohere Rerank for better retrieval precision
- Add RBAC: scope retrieval by user role / classification level
- Add LangSmith tracing for RAG observability
- Swap PostgreSQL for Weaviate for multi-tenant isolation
