from __future__ import annotations
import hashlib
import re
from pathlib import Path
from backend.app.core.ontology import normalize_label
from backend.app.services.calculations import calculate_derived_metrics, calculate_yoy_growth, calculate_qoq_growth, metric_id
from backend.app.services.document_pipeline import PDFParser, DocumentClassifier, SectionDetector, CandidateExtractor
from backend.app.services.inference import build_company_inference
from backend.app.services.validation import validate_document_context, validate_metric_definitions, add_validation
from backend.app.services.valuation import calculate_relative_valuation
from backend.app.services.periods import normalize_period
from backend.app.services.units import normalize_value

STATUS = ["Document identified", "Company identified", "Reporting period identified", "Currency identified",
          "Financial tables scanned", "Financial data validated", "Growth calculated", "Analysis ready"]

def extract_text(path: str) -> str:
    return PDFParser().parse(path).raw_text

def identify(text: str, file_name: str):
    """Identify company/ticker/period/currency/unit/basis from document text.

    Returns a flat tuple (name, ticker, fiscal_year, quarter, currency, unit, basis).
    Fiscal year and quarter are derived from the shared, more robust
    ``normalize_period`` parser so that short forms ("Q1 FY26"), fiscal-year
    ranges ("FY2024-25"), and "quarter/year ended <date>" phrasing all resolve
    consistently everywhere this information is needed.
    """
    company = re.search(r"Company\s*:\s*(.+)", text, re.I)
    ticker = re.search(r"Ticker\s*:\s*([A-Z.]+)", text)
    currency = re.search(r"Currency\s*:\s*([A-Z]{3})", text, re.I)
    unit = re.search(r"Units?\s*:\s*([A-Za-z ]+)", text, re.I)
    basis = "standalone" if re.search(r"standalone", text, re.I) and not re.search(r"consolidated", text, re.I) else "consolidated"
    name = company.group(1).strip() if company else Path(file_name).stem.split("_")[0]
    period = normalize_period(text)
    return (
        name,
        ticker.group(1) if ticker else None,
        period["fiscal_year"],
        period["quarter"],
        currency.group(1).upper() if currency else "INR",
        unit.group(1).strip() if unit else "millions",
        basis,
    )

def _scalar(db, sql, args=()):
    r = db.execute(sql, args).fetchone()
    return r[0] if r else None

def _store_fact(db, company_id, period_id, doc_id, fact, currency, unit, basis):
    canonical = normalize_label(fact.label)
    if not canonical:
        add_validation(db, company_id, period_id, f"Review required: ambiguous metric label '{fact.label}'.", fact.label)
        return None
    mid = metric_id(db, canonical)
    if not mid:
        add_validation(db, company_id, period_id, f"Review required: metric '{canonical}' is not in the ontology.", canonical)
        return None
    display = _scalar(db, "SELECT display_name FROM metric_definitions WHERE id=?", (mid,))
    normalized, normalized_unit = normalize_value(fact.value, unit, canonical)
    cur = db.execute(
        "INSERT INTO sources(document_id,page_number,table_reference,source_text,extraction_confidence) VALUES(?,?,?,?,?)",
        (doc_id, fact.page_number, "candidate financial fact", fact.source_text, fact.confidence),
    )
    source_id = cur.lastrowid
    db.execute(
        """INSERT INTO financial_values(company_id,metric_id,period_id,source_id,value,reported_value,reported_unit,normalized_value,normalized_unit,native_currency,currency,unit,reporting_basis,source_type,original_metric_name,normalized_metric_name,normalization_notes,adjustment_notes,confidence)
        VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
        (company_id, mid, period_id, source_id, normalized, fact.value, unit, normalized, normalized_unit,
         currency, currency, unit, basis, "reported", fact.label, display, fact.normalization_notes,
         fact.adjustment_notes, fact.confidence),
    )
    return canonical

def ingest_pdf(db, path: str) -> dict:
    parsed = PDFParser().parse(path)
    text = parsed.raw_text
    if not text.strip():
        return {"error": "We couldn't read this PDF.", "status": ["PDF could not be read"]}

    file_hash = hashlib.sha256(Path(path).read_bytes()).hexdigest()
    duplicate = _scalar(db, "SELECT id FROM documents WHERE file_hash=?", (file_hash,))
    if duplicate:
        return {"duplicate": True, "document_id": duplicate, "message": "Duplicate document already analyzed.", "status": ["Duplicate document detected"]}

    doc_type = DocumentClassifier().classify(parsed)
    blocks = SectionDetector().detect(parsed)
    facts = CandidateExtractor().extract(blocks)
    name, ticker, fy, q, currency, unit, basis = identify(text, parsed.file_name)
    period = normalize_period(text)
    period_type = period["period_type"]

    company_id = _scalar(db, "SELECT id FROM companies WHERE ticker IS ?", (ticker,)) if ticker else None
    if not company_id:
        cur = db.execute("INSERT INTO companies(name,ticker,is_public) VALUES(?,?,1)", (name, ticker))
        company_id = cur.lastrowid

    cur = db.execute(
        "INSERT INTO documents(company_id,file_name,file_path,file_hash,document_type,status,currency,unit,reporting_basis) VALUES(?,?,?,?,?,?,?,?,?)",
        (company_id, parsed.file_name, path, file_hash, doc_type, "processing", currency, unit, basis),
    )
    doc_id = cur.lastrowid

    period_id = _scalar(
        db,
        "SELECT id FROM reporting_periods WHERE company_id=? AND period_type=? AND fiscal_year=? AND quarter IS ?",
        (company_id, period_type, fy, q),
    )
    if not period_id:
        cur = db.execute(
            "INSERT INTO reporting_periods(company_id,period_type,fiscal_year,quarter,start_date,end_date,reporting_date) VALUES(?,?,?,?,?,?,?)",
            (company_id, period_type, fy, q, period["start_date"], period["end_date"], period["reporting_date"]),
        )
        period_id = cur.lastrowid

    validate_document_context(db, company_id, period_id, currency, unit, basis, text)

    extracted = []
    for fact in facts:
        canonical = _store_fact(db, company_id, period_id, doc_id, fact, currency, unit, basis)
        if canonical:
            extracted.append(canonical)
    if not extracted:
        add_validation(db, company_id, period_id, "No structured financial data could be confidently extracted.", None, "warning")

    calculate_derived_metrics(db, company_id, period_id, basis)
    calculate_yoy_growth(db, company_id, period_id, basis)
    calculate_qoq_growth(db, company_id, period_id, basis)
    calculate_relative_valuation(db, company_id, period_id, basis)
    validate_metric_definitions(db, company_id, period_id)

    inference = build_company_inference(db, company_id, period_id)
    db.execute(
        "INSERT INTO inferences(company_id,period_id,inference_type,text,provider) VALUES(?,?,?,?,?)",
        (company_id, period_id, "company_analysis", inference, "deterministic_stub"),
    )
    db.execute("UPDATE documents SET status='analysis_ready' WHERE id=?", (doc_id,))
    db.commit()

    return {
        "company": name, "company_id": company_id,
        "period": fy if not q else f"{q} {fy}",
        "currency": currency, "unit": unit, "reporting_basis": basis,
        "document_type": doc_type, "parser": parsed.parser, "warnings": parsed.warnings,
        "status": STATUS, "metrics": extracted, "inference": inference,
    }
