from __future__ import annotations
import hashlib
import re
from pathlib import Path
from backend.app.core.ontology import normalize_label
from backend.app.services.calculations import calculate_derived_metrics, calculate_yoy_growth, calculate_qoq_growth, metric_id
from backend.app.services.document_pipeline import PDFParser, OCRParser, DocumentClassifier, SectionDetector, CandidateExtractor
from backend.app.services.table_extraction import extract_table_facts
from backend.app.services.inference import build_company_inference
from backend.app.services.validation import validate_document_context, validate_metric_definitions, add_validation
from backend.app.services.valuation import calculate_relative_valuation
from backend.app.services.periods import normalize_period
from backend.app.services.units import normalize_value, sniff_currency_and_unit

STATUS = ["Document identified", "Company identified", "Reporting period identified", "Currency identified",
          "Financial tables scanned", "Financial data validated", "Growth calculated", "Analysis ready"]

CONFLICT_TOLERANCE = 0.005  # 0.5%: below this, treat repeated reported values as the same fact restated, not a conflict

def extract_text(path: str) -> str:
    return PDFParser().parse(path).raw_text

_CORP_SUFFIX = re.compile(r"\b(limited|ltd\.?|inc\.?|incorporated|corp\.?|corporation|plc|llc|co\.?)\b", re.I)

def _guess_company_name(text: str, file_name: str) -> str:
    """Best-effort company name for real documents with no explicit "Company:"
    field (which almost none have). Prefers an early line carrying a corporate
    suffix (e.g. "Acme Industries Limited"), then falls back to the first
    plausible non-empty line, then the file name as a last resort.
    """
    lines = text.splitlines()
    for line in lines[:15]:
        candidate = line.strip()
        if candidate and 3 <= len(candidate) <= 80 and not re.fullmatch(r"[\d\s./-]+", candidate) and _CORP_SUFFIX.search(candidate):
            return candidate
    for line in lines[:5]:
        candidate = line.strip()
        if candidate and 3 <= len(candidate) <= 80 and not re.fullmatch(r"[\d\s./-]+", candidate):
            return candidate
    return Path(file_name).stem.split("_")[0]

def identify(text: str, file_name: str):
    """Identify company/ticker/period/currency/unit/basis from document text.

    Returns (name, ticker, fiscal_year, quarter, currency, unit, basis,
    currency_uncertain, unit_uncertain). Fiscal year/quarter come from the
    shared normalize_period() parser. Currency/unit prefer an explicit
    "Currency:"/"Units:" field (kept for deterministic fixtures and any
    document that states them plainly) but otherwise fall back to sniffing
    real-world phrasing ("\u20b9 in crores", "US$ million", ...); if neither
    can establish a value confidently, the corresponding *_uncertain flag is
    True so the caller can raise a review-required warning instead of
    silently guessing.
    """
    company = re.search(r"Company\s*:\s*(.+)", text, re.I)
    ticker = re.search(r"Ticker\s*:\s*([A-Z.]+)", text)
    explicit_currency_m = re.search(r"Currency\s*:\s*([A-Z]{3})", text, re.I)
    explicit_unit_m = re.search(r"Units?\s*:\s*([A-Za-z ]+)", text, re.I)
    explicit_currency = explicit_currency_m.group(1).upper() if explicit_currency_m else None
    explicit_unit = explicit_unit_m.group(1).strip() if explicit_unit_m else None
    currency, unit, currency_uncertain, unit_uncertain = sniff_currency_and_unit(text, explicit_currency, explicit_unit)
    basis = "standalone" if re.search(r"standalone", text, re.I) and not re.search(r"consolidated", text, re.I) else "consolidated"
    name = company.group(1).strip() if company else _guess_company_name(text, file_name)
    period = normalize_period(text)
    return (
        name, ticker.group(1) if ticker else None,
        period["fiscal_year"], period["quarter"],
        currency, unit, basis,
        currency_uncertain, unit_uncertain,
    )

def _scalar(db, sql, args=()):
    r = db.execute(sql, args).fetchone()
    return r[0] if r else None

def _get_or_create_period(db, company_id, period: dict) -> int:
    row = db.execute(
        "SELECT id FROM reporting_periods WHERE company_id=? AND period_type=? AND fiscal_year=? AND quarter IS ?",
        (company_id, period["period_type"], period["fiscal_year"], period["quarter"]),
    ).fetchone()
    if row:
        return row[0]
    cur = db.execute(
        "INSERT INTO reporting_periods(company_id,period_type,fiscal_year,quarter,start_date,end_date,reporting_date) VALUES(?,?,?,?,?,?,?)",
        (company_id, period["period_type"], period["fiscal_year"], period["quarter"],
         period.get("start_date"), period.get("end_date"), period.get("reporting_date")),
    )
    return cur.lastrowid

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

    existing = db.execute(
        """SELECT fv.value FROM financial_values fv JOIN metric_definitions md ON md.id=fv.metric_id
        WHERE fv.company_id=? AND fv.period_id=? AND md.canonical_metric=? AND fv.reporting_basis=? AND fv.source_type='reported'""",
        (company_id, period_id, canonical, basis),
    ).fetchall()
    for row in existing:
        prior = row["value"]
        if prior and normalized and abs(normalized - prior) / max(abs(prior), 1e-9) < CONFLICT_TOLERANCE:
            return canonical  # same fact restated (e.g. also appears in a highlights table); don't clutter with a near-duplicate row
    if existing:
        add_validation(db, company_id, period_id,
                        f"Multiple differing reported values found for {display}; review required.", canonical)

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
    if parsed.is_scanned:
        ocr_doc = OCRParser().parse(path)
        if ocr_doc:
            parsed = ocr_doc
    text = parsed.raw_text
    if not text.strip():
        return {"error": "We couldn't read this PDF.", "status": ["PDF could not be read"]}

    file_hash = hashlib.sha256(Path(path).read_bytes()).hexdigest()
    duplicate = _scalar(db, "SELECT id FROM documents WHERE file_hash=?", (file_hash,))
    if duplicate:
        return {"duplicate": True, "document_id": duplicate, "message": "Duplicate document already analyzed.", "status": ["Duplicate document detected"]}

    doc_type = DocumentClassifier().classify(parsed)
    blocks = SectionDetector().detect(parsed)
    line_facts = CandidateExtractor().extract(blocks)
    table_facts = extract_table_facts(parsed.tables) if parsed.tables else []
    all_facts = line_facts + table_facts

    name, ticker, fy, q, currency, unit, basis, currency_uncertain, unit_uncertain = identify(text, parsed.file_name)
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
    period_id = _get_or_create_period(db, company_id, period)

    validate_document_context(db, company_id, period_id, currency, unit, basis, text)
    if currency_uncertain:
        if currency:
            add_validation(db, company_id, period_id, f"Currency inferred as {currency} from limited context (e.g. a bare '$' symbol); please verify this isn't another dollar-denominated currency (CAD, AUD, SGD, HKD, ...).", None)
        else:
            add_validation(db, company_id, period_id, "Currency could not be confidently determined from the document; values are stored without a normalized currency and should be reviewed.", None)
    if unit_uncertain:
        add_validation(db, company_id, period_id, "Reporting unit (crore/lakh/million/etc.) could not be confidently determined; figures are treated as absolute values and should be reviewed.", None)
    if parsed.is_scanned:
        add_validation(db, company_id, period_id, "This document appears image-based; extraction used OCR (or was not possible) and should be reviewed.", None)

    extracted = []
    touched_period_ids = {period_id}
    for fact in all_facts:
        fact_period_id = _get_or_create_period(db, company_id, fact.period) if fact.period else period_id
        fact_basis = fact.basis or basis
        touched_period_ids.add(fact_period_id)
        canonical = _store_fact(db, company_id, fact_period_id, doc_id, fact, currency, unit, fact_basis)
        if canonical:
            extracted.append(canonical)
    if not extracted:
        add_validation(db, company_id, period_id, "No structured financial data could be confidently extracted.", None, "warning")

    for touched_id in touched_period_ids:
        calculate_derived_metrics(db, company_id, touched_id, basis)
        calculate_yoy_growth(db, company_id, touched_id, basis)
        calculate_qoq_growth(db, company_id, touched_id, basis)
        validate_metric_definitions(db, company_id, touched_id)
    calculate_relative_valuation(db, company_id, period_id, basis)

    inference = build_company_inference(db, company_id, period_id)
    db.execute(
        "INSERT INTO inferences(company_id,period_id,inference_type,text,provider) VALUES(?,?,?,?,?)",
        (company_id, period_id, "company_analysis", inference, "deterministic_stub"),
    )
    db.execute("UPDATE documents SET status='analysis_ready' WHERE id=?", (doc_id,))
    db.commit()

    validations = [dict(r) for r in db.execute(
        f"SELECT severity, message, metric FROM validation_events WHERE company_id=? AND period_id IN ({','.join('?' * len(touched_period_ids))}) ORDER BY id",
        (company_id, *touched_period_ids),
    ).fetchall()]

    return {
        "company": name, "company_id": company_id,
        "period": fy if not q else f"{q} {fy}",
        "currency": currency, "unit": unit, "reporting_basis": basis,
        "document_type": doc_type, "parser": parsed.parser, "is_scanned": parsed.is_scanned,
        "warnings": parsed.warnings, "validations": validations,
        "status": STATUS, "metrics": extracted, "inference": inference,
    }
