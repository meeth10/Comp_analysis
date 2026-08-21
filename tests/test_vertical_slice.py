from backend.app.core.repository import connect, init_db
from backend.app.services.bootstrap import seed_metrics
from backend.app.services.pdf_ingestion import ingest_pdf
from backend.app.services.table import financial_table


def db_session(tmp_path):
    db = connect(str(tmp_path/'test.db')); init_db(db); seed_metrics(db); return db

def write_doc(tmp_path, name, revenue):
    p = tmp_path / name
    p.write_text(f"""Company: TCS
Ticker: TCS.NS
{name.split('_')[1]}
Currency: INR
Units: crores
Consolidated
Revenue from Operations: {revenue}
EBITDA: {revenue * 0.25}
PAT: {revenue * 0.18}
Cash: 12000
Total Debt: 3000
""")
    return p

def test_ingestion_normalizes_stores_calculates_and_traces(tmp_path):
    db = db_session(tmp_path)
    write_doc(tmp_path, "TCS_FY2024.pdf", 240000); current = write_doc(tmp_path, "TCS_FY2025.pdf", 261000)
    ingest_pdf(db, str(tmp_path/"TCS_FY2024.pdf")); result = ingest_pdf(db, str(current))
    rows = financial_table(db, 1); metrics = {r["canonical_metric"]: r for r in rows}
    assert result["company"] == "TCS" and result["reporting_basis"] == "consolidated"
    assert metrics["revenue"]["source"]["document_name"] == "TCS_FY2025.pdf"
    assert metrics["ebitda_margin"]["source_type"] == "calculated"
    assert metrics["ebitda_margin"]["formula"] == "ebitda / revenue"
    assert round(metrics["revenue_yoy_growth"]["value"], 4) == 0.0875
    assert "uploaded documents do not provide sufficient detail" in result["inference"]

def test_consolidated_default_when_both_words_present(tmp_path):
    db = db_session(tmp_path); p = tmp_path/"MIX_FY2025.pdf"
    p.write_text("Company: MixCo\nTicker: MIX\nFY2025\nCurrency: USD\nStandalone and Consolidated\nRevenue: 100\n")
    ingest_pdf(db, str(p))
    assert db.execute("SELECT reporting_basis FROM financial_values LIMIT 1").fetchone()[0] == "consolidated"

def test_source_metadata_is_queryable(tmp_path):
    db = db_session(tmp_path); p = write_doc(tmp_path, "TCS_FY2025.pdf", 100); ingest_pdf(db, str(p))
    source = db.execute("SELECT * FROM sources LIMIT 1").fetchone()
    assert source["page_number"] == 1 and "Revenue from Operations" in source["source_text"]
