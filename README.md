# Finance Comps Engine

Local-first public-company financial analysis workstation.

## What this repo now contains

- `backend/`: FastAPI + sqlite3 repository vertical slice for PDF ingestion, normalized storage, calculations, source traceability, and inference text.
- `frontend/`: React/TypeScript desktop-first workstation shell with upload, processing status, financial table, and inference card.
- `database/`: SQLite-ready relational schema and local upload/database location.
- `workers/`: placeholder boundary for background PDF, market-data, FX, and inference jobs.
- `shared/`: placeholder for generated contracts and shared ontology artifacts.
- `tests/`: deterministic tests for ingestion, calculations, FX identity conversion, period normalization, consolidated defaulting, and source metadata.

## Architecture principle

LLMs interpret financial information. Deterministic Python calculates, validates, stores, normalizes, converts FX, and computes multiples.

## Run locally

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn backend.app.main:app --reload
```

In another terminal:

```bash
cd frontend
npm install
npm run dev
```

Upload `sample_documents/TCS_FY2025_mock.pdf` through the UI, or call:

```bash
curl -X POST 'http://localhost:8000/documents/ingest-local?path=sample_documents/TCS_FY2025_mock.pdf'
```

## Implemented vertical slice

```text
PDF/text-backed PDF fixture
→ parse text
→ identify company / period / currency / basis
→ extract reported metric lines
→ normalize labels into canonical metrics
→ store relational financial values with sources
→ calculate margins, net debt, and revenue YoY when prior year exists
→ return financial table with source traceability
→ generate guarded analytical inference without unsupported driver claims
```
