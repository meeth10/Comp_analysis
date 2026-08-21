# Finance Comps Engine

Local-first public-company financial analysis workstation.

## What this repo now contains

- `backend/`: FastAPI-compatible + sqlite3 repository services for staged PDF analysis, normalized storage, validation, calculations, source traceability, valuation, comparison, and inference text.
- `frontend/`: React/TypeScript desktop-first workstation with Home, Companies, Documents, Comparisons, multi-file upload queue, financial table, currency toggle, and source inspector.
- `database/`: SQLite-ready relational schema and local upload/database location.
- `workers/`: placeholder boundary for background PDF, market-data, FX, and inference jobs.
- `shared/`: placeholder for generated contracts and shared ontology artifacts.
- `tests/`: deterministic tests for ingestion, metric normalization, YoY/QoQ, margins, net debt/leverage, valuation multiples, FX identity conversion, period normalization, consolidated defaulting, validation warnings, comparison inference, and source metadata.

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
→ parse page-aware text
→ classify document and detect financial sections
→ identify company / period / currency / basis
→ extract candidate financial facts with page numbers
→ normalize labels into canonical metrics
→ store relational financial values with source, confidence, normalization and adjustment notes
→ validate ambiguity, mixed basis, currency/unit changes and adjusted definitions
→ calculate margins, net debt, net debt / EBITDA, YoY, QoQ and relative valuation when market data exists
→ return financial table with source traceability
→ generate guarded analytical inference without unsupported driver claims
```
