# Finance Comps Engine Architecture

Finance Comps Engine is a local-first research workstation for public-company PDF ingestion, normalized financial storage, deterministic calculations, analyst-style inference, relative valuation, and manual peer comparison.

## Current workstation structure

```text
frontend/ dependency-free desktop workstation: Home, Companies, Comparisons, Documents, upload queue, source inspector
backend/ FastAPI-compatible API, sqlite3 repository, staged document pipeline, calculations, validation, comparison services
workers/ future background jobs for non-blocking parsing, extraction, market data, FX, and inference
database/ SQLite local store plus portable SQL schema and uploaded documents
shared/ shared contracts and metric taxonomy exports
tests/ deterministic calculation, period, source-traceability, validation, valuation, comparison tests
Finance Comps Engine is a local-first research workstation for public-company PDF ingestion, normalized financial storage, deterministic calculations, analyst-style inference, and relative comps.

## Milestone 1 vertical slice

```text
frontend/ React TypeScript workstation shell
backend/ FastAPI API, sqlite3 repository, ingestion/calculation/inference services
workers/ future background jobs for parsing, extraction, market data, inference
database/ SQLite local store plus portable SQL schema and uploaded documents
shared/ shared contracts and metric taxonomy exports
tests/ deterministic calculation, period, source-traceability, ingestion tests
```

## Processing pipeline

```text
PDF Parser -> Page-aware document representation -> Section Detector -> Candidate Facts
-> Semantic Normalization -> Validation -> Financial Database -> Calculation Engine
-> Valuation / Comparison Engine -> Inference Agent -> Workstation UI
Document Parser -> Document Classifier -> Financial Extraction -> Metric Normalizer
-> Validation Engine -> Financial Database -> Calculation Engine -> Inference Agent -> UI table
```

LLMs may interpret ambiguous language and generate analytical observations. Deterministic Python owns arithmetic, period alignment, FX conversion, valuation multiples, source-of-truth storage, and validation.

## Data model

Core financial facts remain queryable relational rows: companies, documents, reporting periods, metric definitions, financial values, sources, FX rates, market data, comparisons, inferences, and validation events. Financial values preserve original labels, canonical metrics, source type (`reported`, `calculated`, `inferred`), formulas for calculated values, confidence, native currency, unit, reporting basis, normalization notes, and adjustment notes.
Core financial facts are queryable relational rows: companies, documents, reporting periods, metric definitions, financial values, sources, FX rates, market data, comparisons, inferences, and validation events. Financial values preserve original labels, canonical metrics, source type (`reported`, `calculated`, `inferred`), formulas for calculated values, confidence, native currency, unit, and reporting basis.

## V1 local-first choices

- SQLite is the default local database; the repository boundary and portable SQL schema are designed to move to PostgreSQL/SQLAlchemy later.
- Uploaded PDFs are stored under `database/uploads/`.
- `MarketDataProvider` abstracts yfinance; valuation multiples are calculated internally from fundamentals plus market data.
- `FXProvider` abstracts free FX sources; Frankfurter is the first implementation, identity conversion is offline, and non-identity failures raise explicit errors.
- `LLMProvider` supports Ollama and OpenAI-compatible cloud endpoints without coupling business logic to one vendor.
- Real PDF integration depends on local PDF extraction dependencies and user-supplied legally accessible PDFs; deterministic fixtures keep the pipeline testable without pretending to be genuine public PDFs.
- `MarketDataProvider` abstracts yfinance.
- `FXProvider` abstracts free FX sources; Frankfurter is the first implementation.
- `LLMProvider` supports Ollama and OpenAI-compatible cloud endpoints without coupling business logic to one vendor.
