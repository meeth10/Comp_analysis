from pathlib import Path
try:
    from fastapi import FastAPI, UploadFile, File
    from fastapi.middleware.cors import CORSMiddleware
except ModuleNotFoundError:  # allows local tests without optional web deps installed
    FastAPI = None
from backend.app.core.repository import connect, init_db
from backend.app.services.bootstrap import seed_metrics
from backend.app.services.pdf_ingestion import ingest_pdf
from backend.app.services.table import financial_table

if FastAPI:
    app = FastAPI(title="Finance Comps Engine", version="0.1.0")
    app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])
    @app.on_event("startup")
    def startup():
        Path("database/uploads").mkdir(parents=True, exist_ok=True)
        with connect() as db: init_db(db); seed_metrics(db)
    @app.get("/health")
    def health(): return {"status":"ok"}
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
else:
    app = None
