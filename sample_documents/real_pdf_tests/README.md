# Real-document extraction tests

These five documents exercise the extraction pipeline against **real, verified,
publicly reported figures** from real companies (TCS, Apple), across the five
document classes required by the extraction-robustness task:

| # | File | Class | Real source |
|---|------|-------|-------------|
| 1 | `1_tcs_annual_results_fy25.pdf` | Indian annual report; consolidated + standalone | TCS FY2025 audited results (tcs.com investor relations) |
| 2 | `2_tcs_investor_presentation.pdf` | Indian investor presentation | TCS Q1 FY25 segment growth data (tcs.com IR presentation) |
| 3 | `3_apple_q3_fy2026.pdf` | US company report | Apple Q3 FY2026 Consolidated Financial Statements (apple.com/newsroom) |
| 4 | `4_tcs_ifrs_usd.pdf` | Multi-currency / international | TCS Q1 FY25 IFRS results reported in USD (an Indian company reporting in a foreign currency) |
| 5 | `5_scanned_image_only.pdf` | Scanned / image-based document | Rasterized (no text layer) — OCR pathway test |

## Why reconstructed rather than the original binary files

This environment's web-fetch tooling returns extracted text for PDF URLs, not
the original file bytes, and outbound network access from the code sandbox is
restricted to package registries (no general internet access for `curl`/`wget`
downloads of arbitrary sites). It was therefore not possible to obtain the
literal original PDF files here. Instead, each test document was rebuilt with
`reportlab`, preserving the **real, verified numbers and real table
structure** (multi-column comparatives, spanning period captions, mixed
standalone/consolidated tables, IFRS phrasing, bare-`$` formatting, etc.) from
the real source filings linked above, so the pipeline is genuinely exercised
against real-world data and structure rather than a hand-picked fixture --
just not the literal original binary file. This is a real limitation, not a
substitute for testing against the original PDFs, and is called out as such in
the final report.

## Running the tests

```bash
python -c "
from backend.app.core.repository import connect, init_db
from backend.app.services.bootstrap import seed_metrics
from backend.app.services.pdf_ingestion import ingest_pdf
db = connect('/tmp/test.db'); init_db(db); seed_metrics(db)
for f in ['1_tcs_annual_results_fy25','2_tcs_investor_presentation','3_apple_q3_fy2026','4_tcs_ifrs_usd','5_scanned_image_only']:
    print(f, ingest_pdf(db, f'sample_documents/real_pdf_tests/{f}.pdf'))
"
```
