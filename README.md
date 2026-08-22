# Finance Comps Engine

Local-first public-company financial analysis workstation.

## What works now

- Backend: SQLite-backed services for staged PDF analysis, normalized storage, validation, deterministic calculations, source traceability, historical/reported valuation multiples, comparison, and deterministic fallback inference.
- Frontend: dependency-free local web workstation with Home, Companies, Documents, Comparisons, multi-file upload queue, financial table, native/USD display toggle, comparison period visibility, and source inspector.
- Documents: page-aware parsing through `pypdf` when installed, with a deterministic text/minimal-PDF fallback for local tests.
- Calculations: margins, net debt, net debt / EBITDA, YoY, QoQ, basis-point margin changes, and valuation multiples when compatible market data exists.
- Validation: mixed consolidated/standalone detection, currency/unit changes, adjusted metric definitions, no confident extraction, and valuation currency mismatch warnings.
- Tests: deterministic coverage for ingestion, period normalization, units, FX identity metadata, YoY/QoQ, page traceability, duplicate uploads, comparison period mismatch, valuation unit alignment, and API-smokeable services.

## What this repo contains

- `backend/`: FastAPI + sqlite3 repository for PDF ingestion, normalized storage, calculations, source traceability, and inference text.
- `frontend/`: dependency-free desktop-first workstation shell with upload, processing status, financial table, and inference card.
- `database/`: SQLite-ready relational schema and local upload/database location.
- `workers/`: placeholder boundary for background PDF, market-data, FX, and inference jobs.
- `shared/`: placeholder for generated contracts and shared ontology artifacts.
- `tests/`: deterministic tests for ingestion, calculations, FX identity conversion, period normalization, consolidated defaulting, and source metadata.

## Important limitations

- Real-world PDF extraction is V1-grade: deterministic and page-aware, but not a universal PDF table extraction engine.
- LLM inference is provider-ready, but the default output is explicitly labeled deterministic fallback analysis.
- USD comparison display exists in the UI, but full persisted FX-normalized display is still limited to provider/data plumbing and identity tests unless rates are supplied.
- Market data provider abstraction exists; valuation tests use stored market data so ratios are calculated by this engine rather than Yahoo-derived ratios.
- This repo does not vendor genuine public PDFs. See `docs/REAL_PDF_TEST.md` for the real-PDF integration procedure.

## Architecture principle

LLMs interpret financial information. Deterministic Python calculates, validates, stores, normalizes units, handles valuation math, and preserves traceability.

## Run locally

Backend, using real `uvicorn` when it is installed:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

If `uvicorn`/`fastapi` cannot be installed in your environment, a dependency-free
stdlib fallback server is included and can be run instead (same API surface,
not a production ASGI server):

```bash
python -m local_asgi_fallback backend.app.main:app --host 127.0.0.1 --port 8000
```

Frontend, in another terminal:

```bash
cd frontend
npm install
npm run dev
```

Build frontend:

```bash
cd frontend
npm run build
```

Upload `sample_documents/TCS_FY2025_mock.pdf` through the UI, or call:

```bash
curl -X POST 'http://127.0.0.1:8000/documents/ingest-local?path=sample_documents/TCS_FY2025_mock.pdf'
```

## Implemented pipeline

```text
PDF/text/minimal-PDF fixture
→ page-aware text extraction
→ document classification and financial-section detection
→ company / period / currency / unit / basis identification
→ candidate financial fact extraction with source pages
→ canonical metric normalization
→ reported + normalized unit storage
→ validation warnings for ambiguous or incompatible data
→ deterministic margins / net debt / YoY / QoQ / valuation where inputs are compatible
→ financial table with source traceability
→ deterministic fallback inference labeled as deterministic
```
