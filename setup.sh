#!/usr/bin/env bash
# setup.sh — Bootstrap the security RAG MVP on your local machine
# Usage: chmod +x setup.sh && ./setup.sh

set -euo pipefail

echo "🔐 Security RAG — MVP Setup"
echo "================================"

# 1. Check prerequisites
command -v python3 >/dev/null || { echo "❌ python3 required"; exit 1; }
command -v pip >/dev/null    || { echo "❌ pip required"; exit 1; }
command -v docker >/dev/null || { echo "❌ docker required"; exit 1; }

PYTHON_VERSION=$(python3 -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')
echo "✅ Python $PYTHON_VERSION detected"

# 2. Create .env from example if it doesn't exist
if [ ! -f .env ]; then
  cp .env.example .env
  echo "📝 Created .env — fill in your OPENAI_API_KEY and POSTGRES_PASSWORD before continuing"
  echo "   Then re-run this script."
  exit 0
fi

# 3. Create virtualenv
if [ ! -d .venv ]; then
  python3 -m venv .venv
  echo "✅ Virtualenv created at .venv"
fi

source .venv/bin/activate
echo "✅ Virtualenv activated"

# 4. Install Python dependencies
pip install --upgrade pip -q
pip install -r requirements.txt -q
echo "✅ Python packages installed"

# 5. Start PostgreSQL with pgvector via Docker Compose
docker compose up -d postgres
echo "⏳ Waiting for PostgreSQL to be ready..."
sleep 5

# Verify DB is up
docker compose exec postgres pg_isready -U raguser -d security_rag \
  && echo "✅ PostgreSQL + pgvector ready" \
  || { echo "❌ PostgreSQL failed to start — check docker compose logs"; exit 1; }

# 6. Create data directories
mkdir -p data/raw data/processed
echo "✅ Data directories created"

echo ""
echo "🎉 Setup complete! Next steps:"
echo ""
echo "  1. Add your documents to ./data/raw/"
echo "  2. Ingest them:  python -m ingestion.ingest --path ./data/raw"
echo "  3. Start the API: uvicorn api.main:app --reload"
echo "  4. Query it:      curl -X POST http://localhost:8000/query \\"
echo "                         -H 'Content-Type: application/json' \\"
echo "                         -d '{\"query\": \"What CVEs affect our Kubernetes version?\"}'"
