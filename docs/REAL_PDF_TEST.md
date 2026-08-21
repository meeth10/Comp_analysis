# Real PDF Integration Test Procedure

This repository does not vendor public-company PDFs because they are large and may be subject to redistribution limits. To test a genuine financial PDF locally:

1. Download a legally accessible public-company financial PDF from the issuer or regulator website, for example an annual report, quarterly result PDF, or financial statement PDF.
2. Install the optional PDF extractor dependency:

```bash
python -m pip install pypdf
```

3. Start the backend:

```bash
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

4. Ingest the document:

```bash
curl -X POST 'http://127.0.0.1:8000/documents/ingest-local?path=/absolute/path/to/real-financial-report.pdf'
```

5. Verify the API response and `GET /companies/{id}/financials` contain:

- company identity or a clear manual-review need,
- normalized fiscal period,
- currency and unit,
- consolidated/standalone basis,
- at least five extracted reported financial metrics where the source PDF exposes them as extractable text,
- source page numbers,
- derived margins when revenue and profit metrics exist,
- YoY/QoQ only when matching prior periods are already loaded.

## Current environment note

Network access to download public PDFs was blocked by proxy `403 Forbidden` during this run, so the mandatory genuine-PDF workflow is documented but not executed here. The automated test suite uses deterministic fixtures and a page-aware parser path; it does not pretend those fixtures are genuine public PDFs.
