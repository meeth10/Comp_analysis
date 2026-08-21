from backend.app.core.repository import connect, init_db
from backend.app.services.bootstrap import seed_metrics
from backend.app.services.pdf_ingestion import ingest_pdf
from backend.app.services.table import financial_table
from backend.app.services.comparison import build_comparison
from backend.app.providers.fx import FrankfurterFXProvider


def db_session(tmp_path):
    db=connect(str(tmp_path/'test.db')); init_db(db); seed_metrics(db); return db

def write_doc(tmp_path, name, company='TCS', ticker='TCS.NS', body=''):
    p=tmp_path/name; p.write_text(body); return p

def test_page_traceability_revenue_page_1_ebitda_page_2(tmp_path):
    db=db_session(tmp_path)
    p=write_doc(tmp_path,'TRACE_FY2025.pdf', body='Company: TraceCo\nTicker: TRACE\nFY2025\nCurrency: INR\nUnits: crores\nConsolidated\nRevenue: 100\fEBITDA: 25\n')
    ingest_pdf(db,str(p)); rows={r['canonical_metric']:r for r in financial_table(db,1)}
    assert rows['revenue']['source']['page_number']==1
    assert rows['ebitda']['source']['page_number']==2


def test_unit_normalization_preserves_reported_and_calculates_on_normalized(tmp_path):
    db=db_session(tmp_path)
    p=write_doc(tmp_path,'UNIT_FY2025.pdf', body='Company: UnitCo\nTicker: UNIT\nFY2025\nCurrency: INR\nUnits: crores\nConsolidated\nRevenue: 261000\nPAT: 48000\n')
    ingest_pdf(db,str(p)); rows={r['canonical_metric']:r for r in financial_table(db,1)}
    assert rows['revenue']['reported_value']==261000
    assert rows['revenue']['reported_unit']=='crores'
    assert rows['revenue']['normalized_value']==2_610_000_000_000
    assert rows['pat_margin']['value']==48000/261000


def test_valuation_unit_alignment_and_invalid_denominators(tmp_path):
    db=db_session(tmp_path)
    p=write_doc(tmp_path,'VAL_FY2025.pdf', body='Company: ValCo\nTicker: VAL\nFY2025\nCurrency: INR\nUnits: crores\nConsolidated\nRevenue: 261000\nEBITDA: 66300\nEBIT: 64000\nPAT: 48000\nFree Cash Flow: 47000\nBook Value: 120000\n')
    ingest_pdf(db,str(p))
    db.execute("INSERT INTO market_data(company_id,ticker,market_cap,enterprise_value,currency,unit,source) VALUES(?,?,?,?,?,?,?)", (1,'VAL',1800000,1791000,'INR','crores','test'))
    from backend.app.services.valuation import calculate_relative_valuation
    calculate_relative_valuation(db,1,1); rows={r['canonical_metric']:r for r in financial_table(db,1)}
    assert round(rows['p_e']['value'],2)==37.5
    assert round(rows['ev_ebitda']['value'],2)==27.01
    # Negative PAT should not produce a nonsensical P/E.
    p2=write_doc(tmp_path,'NEG_FY2025.pdf', body='Company: NegCo\nTicker: NEG\nFY2025\nCurrency: INR\nUnits: crores\nConsolidated\nRevenue: 100\nPAT: -5\n')
    ingest_pdf(db,str(p2)); db.execute("INSERT INTO market_data(company_id,ticker,market_cap,currency,unit,source) VALUES(?,?,?,?,?,?)", (2,'NEG',100,'INR','crores','test'))
    calculate_relative_valuation(db,2,2); neg={r['canonical_metric']:r for r in financial_table(db,2)}
    assert 'p_e' not in neg


def test_comparison_period_alignment_flags_mismatch(tmp_path):
    db=db_session(tmp_path)
    ingest_pdf(db,str(write_doc(tmp_path,'A_FY2025.pdf', body='Company: A\nTicker: A\nFY2025\nCurrency: USD\nUnits: millions\nConsolidated\nRevenue: 100\nEBITDA: 20\n')))
    ingest_pdf(db,str(write_doc(tmp_path,'B_Q1FY2026.pdf', body='Company: B\nTicker: B\nQ1 FY26\nCurrency: USD\nUnits: millions\nConsolidated\nRevenue: 50\nEBITDA: 10\n')))
    comp=build_comparison(db,[1,2], period_type='annual', fiscal_year='FY2025')
    assert comp['requested_period']['fiscal_year']=='FY2025'
    assert comp['companies'][0]['period_mismatch'] is None
    assert 'unavailable' in comp['companies'][1]['period_mismatch']


def test_duplicate_upload_and_unreadable_pdf(tmp_path):
    db=db_session(tmp_path)
    p=write_doc(tmp_path,'DUP_FY2025.pdf', body='Company: Dup\nTicker: DUP\nFY2025\nCurrency: USD\nUnits: millions\nConsolidated\nRevenue: 100\n')
    ingest_pdf(db,str(p)); second=ingest_pdf(db,str(p))
    assert second['duplicate'] is True
    empty=write_doc(tmp_path,'EMPTY.pdf', body='')
    assert ingest_pdf(db,str(empty))['error']=="We couldn't read this PDF."


def test_fx_identity_and_historical_date_metadata():
    rate=FrankfurterFXProvider().get_rate('USD','USD')
    assert rate['rate']==1.0 and rate['requested_date'] is None and rate['source']=='identity'
