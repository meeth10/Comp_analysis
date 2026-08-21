# Finance Comps Engine Architecture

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
Document Parser -> Document Classifier -> Financial Extraction -> Metric Normalizer
-> Validation Engine -> Financial Database -> Calculation Engine -> Inference Agent -> UI table
```

LLMs may interpret ambiguous language and generate analytical observations. Deterministic Python owns arithmetic, period alignment, FX conversion, valuation multiples, source-of-truth storage, and validation.

## Data model

Core financial facts are queryable relational rows: companies, documents, reporting periods, metric definitions, financial values, sources, FX rates, market data, comparisons, inferences, and validation events. Financial values preserve original labels, canonical metrics, source type (`reported`, `calculated`, `inferred`), formulas for calculated values, confidence, native currency, unit, and reporting basis.

## V1 local-first choices

- SQLite is the default local database; the repository boundary and portable SQL schema are designed to move to PostgreSQL/SQLAlchemy later.
- Uploaded PDFs are stored under `database/uploads/`.
- `MarketDataProvider` abstracts yfinance.
- `FXProvider` abstracts free FX sources; Frankfurter is the first implementation.
- `LLMProvider` supports Ollama and OpenAI-compatible cloud endpoints without coupling business logic to one vendor.
