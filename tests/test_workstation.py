from backend.app.core.repository import connect, init_db
from backend.app.services.bootstrap import seed_metrics
from backend.app.services.pdf_ingestion import ingest_pdf
from backend.app.services.table import financial_table
from backend.app.services.comparison import build_comparison


def db_session(tmp_path):
    db=connect(str(tmp_path/'test.db')); init_db(db); seed_metrics(db); return db

def write_doc(tmp_path, name, company, ticker, fy, q, revenue, ebitda, pat, extra=''):
    p=tmp_path/name
    p.write_text(f"""Company: {company}
Ticker: {ticker}
{q+' ' if q else ''}{fy}
Currency: INR
Units: crores
Consolidated
Revenue: {revenue}
EBITDA: {ebitda}
PAT: {pat}
EPS: {pat/100}
Free Cash Flow: {pat*.8}
Cash: 100
Total Debt: 50
{extra}
""")
    return p

def test_qoq_growth_and_comparison_inference(tmp_path):
    db=db_session(tmp_path)
    ingest_pdf(db, str(write_doc(tmp_path,'TCS_Q1.pdf','TCS','TCS.NS','FY2026','Q1',100,25,18)))
    ingest_pdf(db, str(write_doc(tmp_path,'TCS_Q2.pdf','TCS','TCS.NS','FY2026','Q2',120,36,24)))
    ingest_pdf(db, str(write_doc(tmp_path,'INFY_Q2.pdf','Infosys','INFY.NS','FY2026','Q2',110,22,18)))
    rows={r['canonical_metric']:r for r in financial_table(db,1)}
    assert round(rows['revenue_qoq_growth']['value'],4)==0.2
    assert rows['net_debt_to_ebitda']['formula']=='net_debt / ebitda'
    comp=build_comparison(db,[1,2])
    assert 'selected peer set' in comp['inference']

def test_validation_flags_adjusted_metric_and_mixed_basis(tmp_path):
    db=db_session(tmp_path)
    p=write_doc(tmp_path,'ADJ_FY2025.pdf','AdjustedCo','ADJ','FY2025','',100,30,10,'Standalone and Consolidated\nAdjusted EBITDA: 35\n')
    ingest_pdf(db,str(p))
    warnings=[r['message'] for r in db.execute('SELECT message FROM validation_events').fetchall()]
    assert any('Consolidated and standalone' in w for w in warnings)
    assert any('Adjusted EBITDA' in w for w in warnings)

def test_page_aware_text_fixture_source_page(tmp_path):
    db=db_session(tmp_path)
    p=tmp_path/'PAGE_FY2025.pdf'
    p.write_text('Company: PageCo\nTicker: PAGE\nFY2025\nCurrency: USD\nUnits: millions\nConsolidated\fRevenue: 200\nEBITDA: 50\n')
    ingest_pdf(db,str(p))
    rows={r['canonical_metric']:r for r in financial_table(db,1)}
    assert rows['revenue']['source']['page_number']==2

def test_relative_valuation_calculated_from_market_data(tmp_path):
    db=db_session(tmp_path)
    ingest_pdf(db, str(write_doc(tmp_path,'VAL_FY2025.pdf','ValCo','VAL','FY2025','',100,25,10)))
    db.execute("INSERT INTO market_data(company_id,ticker,price,market_cap,enterprise_value,currency,unit,source) VALUES(?,?,?,?,?,?,?,?)", (1,'VAL',10,200,250,'INR','crores','test'))
    from backend.app.services.valuation import calculate_relative_valuation
    calculate_relative_valuation(db,1,1)
    rows={r['canonical_metric']:r for r in financial_table(db,1)}
    assert rows['p_e']['value']==20
    assert rows['ev_ebitda']['value']==10
    assert rows['fcf_yield']['formula']=='free_cash_flow / market_cap'
