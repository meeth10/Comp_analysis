from pathlib import Path
from re import sub
try:
    from fastapi import FastAPI, UploadFile, File
    from fastapi.middleware.cors import CORSMiddleware
except ModuleNotFoundError:
try:
    from fastapi import FastAPI, UploadFile, File
    from fastapi.middleware.cors import CORSMiddleware
except ModuleNotFoundError:  # allows local tests without optional web deps installed
    FastAPI = None
from backend.app.core.repository import connect, init_db
from backend.app.services.bootstrap import seed_metrics
from backend.app.services.pdf_ingestion import ingest_pdf
from backend.app.services.table import financial_table
from backend.app.services.comparison import company_list, document_list, build_comparison, validation_list

if FastAPI:
    app = FastAPI(title="Finance Comps Engine", version="0.2.0")

if FastAPI:
    app = FastAPI(title="Finance Comps Engine", version="0.1.0")
    app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])
    @app.on_event("startup")
    def startup():
        Path("database/uploads").mkdir(parents=True, exist_ok=True)
        with connect() as db: init_db(db); seed_metrics(db)
    @app.get("/health")
    def health(): return {"status":"ok"}
    @app.get("/companies")
    def companies():
        with connect() as db: return company_list(db)
    @app.get("/documents")
    def documents():
        with connect() as db: return document_list(db)
    @app.post("/documents/upload")
    async def upload_document(file: UploadFile = File(...)):
        if not file.filename.lower().endswith(".pdf"): return {"error":"Only PDF uploads are supported in V1."}
        safe_name = sub(r"[^A-Za-z0-9._-]", "_", Path(file.filename).name)
        path=Path("database/uploads")/safe_name; path.write_bytes(await file.read())
    @app.post("/documents/upload")
    async def upload_document(file: UploadFile = File(...)):
        if not file.filename.lower().endswith(".pdf"): return {"error":"Only PDF uploads are supported in V1."}
        path=Path("database/uploads")/file.filename; path.write_bytes(await file.read())
        with connect() as db: return ingest_pdf(db,str(path))
    @app.post("/documents/ingest-local")
    def ingest_local(path: str):
        with connect() as db: return ingest_pdf(db,path)
    @app.get("/companies/{company_id}/financials")
    def company_financials(company_id: int):
        with connect() as db: return financial_table(db,company_id)
    @app.get("/companies/{company_id}/validations")
    def company_validations(company_id: int):
        with connect() as db: return validation_list(db, company_id)
    @app.get("/comparisons/build")
    def compare(company_ids: str, period_type: str | None = None, fiscal_year: str | None = None, quarter: str | None = None):
        ids=[int(x) for x in company_ids.split(',') if x.strip()]
        with connect() as db: return build_comparison(db, ids, period_type, fiscal_year, quarter)
else:
    app = None
