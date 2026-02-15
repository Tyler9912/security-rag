# 🔐 Security Engineering RAG

> A production-grade Retrieval-Augmented Generation system for security knowledge bases — queryable via natural language, grounded in MITRE ATT&CK, NIST CSF, and NIST SP 800-53.

![Python](https://img.shields.io/badge/Python-3.11+-blue?style=flat-square&logo=python)
![Docker](https://img.shields.io/badge/Docker-Containerized-2496ED?style=flat-square&logo=docker)
![FastAPI](https://img.shields.io/badge/FastAPI-REST_API-009688?style=flat-square&logo=fastapi)
![pgvector](https://img.shields.io/badge/pgvector-Vector_Store-336791?style=flat-square&logo=postgresql)
![OpenAI](https://img.shields.io/badge/OpenAI-GPT--4o-412991?style=flat-square&logo=openai)

---

## What This Is

Security teams spend hours manually cross-referencing threat frameworks. This system lets you ask natural language questions across your entire security knowledge base and get synthesized, source-attributed answers in seconds.

**Example queries this system answers:**

```
"Which 800-53 controls mitigate T1003 OS Credential Dumping?"
"What ATT&CK techniques are used in credential dumping and how does NIST CSF tell me to respond?"
"Map AC-6 least privilege to ATT&CK privilege escalation techniques"
"What detection methods exist for T1078 Valid Accounts?"
```

---

## Architecture

```
Documents (MD, PDF, TXT)
        │
        ▼
┌───────────────────┐
│  Secret Scanner   │  ← Presidio PII + regex (blocks credentials before indexing)
└────────┬──────────┘
         │
         ▼
┌───────────────────┐
│  LlamaIndex       │  ← Chunking (512 tokens, 64 overlap) + embedding
│  Ingestion        │
└────────┬──────────┘
         │
         ▼
┌───────────────────┐
│  PostgreSQL       │  ← pgvector HNSW index, cosine similarity
│  + pgvector       │  ← Running in Docker, persistent volume
└────────┬──────────┘
         │
         ▼
┌───────────────────┐
│  FastAPI          │  ← REST API, /query endpoint, /health
│  Query Engine     │  ← LlamaIndex retriever, top-k=5
└────────┬──────────┘
         │
         ▼
┌───────────────────┐
│  GPT-4o           │  ← Synthesizes answer from retrieved chunks
└────────┬──────────┘
         │
         ▼
  Answer + Sources + Similarity Scores
  Saved to responses/response_NNN.json
```

---

## Knowledge Base

| Framework | Coverage | Source |
|-----------|----------|--------|
| MITRE ATT&CK Enterprise | ~700 techniques | STIX JSON via mitre-attack/attack-stix-data |
| NIST CSF 2.0 | All 6 functions, categories, subcategories | NIST OSCAL |
| NIST SP 800-53 Rev 5 | ~1,000 controls + enhancements | NIST OSCAL |
| Custom Runbooks | Unlimited | Drop `.md` or `.pdf` into `data/raw/` |

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Vector Store | PostgreSQL 16 + pgvector (Docker) |
| Embeddings | OpenAI `text-embedding-3-small` (1536-dim) |
| LLM | GPT-4o |
| Orchestration | LlamaIndex 0.10 |
| API | FastAPI + Uvicorn |
| Secret Scanning | Microsoft Presidio + custom regex |
| Containerization | Docker Desktop + Docker Compose |

---

## Security Design

This system was built with security-first principles:

- **Pre-ingestion secret scanning** — documents containing API keys, private keys, JWT tokens, AWS credentials, or high-confidence PII are **rejected before they enter the vector store**
- **Audit logging** — every query is recorded with timestamp, user ID, retrieved sources, and full response
- **No raw data exposure** — the API returns synthesized answers, not raw document chunks
- **Environment isolation** — all credentials in `.env`, never hardcoded

---

## Getting Started

### Prerequisites

- Docker Desktop
- Python 3.11+
- OpenAI API key

### Quick Start

```bash
# 1. Clone the repo
git clone https://github.com/YOUR_USERNAME/security-rag.git
cd security-rag

# 2. Configure environment
cp .env.example .env
# Edit .env and add your OPENAI_API_KEY

# 3. Start the database
docker compose up -d

# 4. Create virtual environment and install dependencies
python -m venv .venv
source .venv/bin/activate        # Linux/Mac
.venv\Scripts\Activate.ps1       # Windows PowerShell

pip install -r requirements.txt

# 5. Download and ingest frameworks
python scripts/fetch_frameworks.py    # MITRE ATT&CK + NIST CSF
python scripts/fetch_800_53.py        # NIST SP 800-53

python -m ingestion.ingest --path ./data/raw

# 6. Start the API
uvicorn api.main:app --reload

# 7. Query it
curl -X POST http://localhost:8000/query \
  -H "Content-Type: application/json" \
  -d '{"query": "Which 800-53 controls mitigate T1003?", "user_id": "analyst-1"}'
```

### Windows PowerShell

```powershell
# Query with logging
powershell -ExecutionPolicy Bypass -File .\query.ps1 "Which 800-53 controls mitigate T1003?"
```

---

## Project Structure

```
security-rag/
├── api/
│   └── main.py              # FastAPI app, query endpoint, startup
├── ingestion/
│   ├── ingest.py            # Document ingestion pipeline
│   └── secret_scanner.py    # PII and secret detection
├── scripts/
│   ├── fetch_frameworks.py  # Downloads MITRE ATT&CK + NIST CSF
│   ├── fetch_800_53.py      # Downloads NIST SP 800-53 Rev 5
│   └── init_db.sql          # PostgreSQL schema + pgvector setup
├── data/
│   └── raw/                 # Drop your documents here
├── responses/               # Auto-saved query responses (JSON)
├── docker-compose.yml       # PostgreSQL + pgvector container
├── requirements.txt
├── query.ps1                # PowerShell query runner with logging
└── .env.example
```

---

## API Reference

### `POST /query`

```json
{
  "query": "What ATT&CK techniques target Active Directory?",
  "user_id": "analyst-1"
}
```

**Response:**
```json
{
  "answer": "Several ATT&CK techniques target Active Directory...",
  "source_nodes": [
    {
      "text": "...",
      "score": 0.6882,
      "source": "T1003_OS_Credential_Dumping.md"
    }
  ]
}
```

### `GET /health`

```json
{ "status": "ok" }
```

---

## Roadmap

- [ ] Hybrid search (BM25 + vector) for exact CVE ID matching
- [ ] Cohere Rerank for improved retrieval precision
- [ ] RBAC — scope retrieval by user role / classification level
- [ ] LangSmith observability integration
- [ ] Slack bot interface for SOC team queries

---

## Related Projects

- **[LLM Red Team Evaluator](https://github.com/YOUR_USERNAME/llm-redteam)** — automated adversarial testing framework that benchmarks this RAG system's robustness against 1,000 attack prompts across 8 categories

---

*Built as part of a security engineering portfolio focused on AI/LLM security systems.*
