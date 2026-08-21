from backend.app.services.calculations import value_row

COMPARISON_METRICS = ["revenue_yoy_growth","ebitda_yoy_growth","pat_yoy_growth","eps_yoy_growth","ebitda_margin","ebit_margin","pat_margin","roe","roic","free_cash_flow","fcf_margin","net_debt","net_debt_to_ebitda"]
VALUATION_METRICS = ["p_e","ev_ebitda","ev_ebit","ev_sales","p_b","fcf_yield"]

def period_label(period):
    if not period: return None
    return f"{period['quarter']} {period['fiscal_year']}" if period["quarter"] else period["fiscal_year"]

def latest_period(db, company_id):
    return db.execute("SELECT * FROM reporting_periods WHERE company_id=? ORDER BY fiscal_year DESC, CASE COALESCE(quarter,'') WHEN 'Q4' THEN 4 WHEN 'Q3' THEN 3 WHEN 'Q2' THEN 2 WHEN 'Q1' THEN 1 ELSE 0 END DESC LIMIT 1", (company_id,)).fetchone()

def find_period(db, company_id, period_type, fiscal_year, quarter=None):
    return db.execute("SELECT * FROM reporting_periods WHERE company_id=? AND period_type=? AND fiscal_year=? AND quarter IS ?", (company_id, period_type, fiscal_year, quarter)).fetchone()

def company_list(db):
    return [dict(r) for r in db.execute("SELECT id,name,ticker,sector FROM companies ORDER BY name").fetchall()]

def document_list(db):
    return [dict(r) for r in db.execute("SELECT d.*, c.name company_name FROM documents d LEFT JOIN companies c ON c.id=d.company_id ORDER BY d.id DESC").fetchall()]

def validation_list(db, company_id=None):
    if company_id:
        return [dict(r) for r in db.execute("SELECT * FROM validation_events WHERE company_id=? ORDER BY id DESC", (company_id,)).fetchall()]
    return [dict(r) for r in db.execute("SELECT * FROM validation_events ORDER BY id DESC").fetchall()]

def _requested_or_common_period(db, company_ids, period_type=None, fiscal_year=None, quarter=None):
    if period_type and fiscal_year:
        return {"period_type": period_type, "fiscal_year": fiscal_year, "quarter": quarter}
    periods=[latest_period(db, cid) for cid in company_ids]
    periods=[p for p in periods if p]
    annual=[p for p in periods if p["period_type"]=="annual"]
    if annual:
        fy=max(p["fiscal_year"] for p in annual)
        return {"period_type":"annual","fiscal_year":fy,"quarter":None}
    if periods:
        p=periods[0]
        return {"period_type":p["period_type"],"fiscal_year":p["fiscal_year"],"quarter":p["quarter"]}
    return {"period_type":"annual","fiscal_year":"FY2025","quarter":None}

def build_comparison(db, company_ids, period_type=None, fiscal_year=None, quarter=None):
    requested=_requested_or_common_period(db, company_ids, period_type, fiscal_year, quarter)
    companies=[]
    for cid in company_ids:
        company=db.execute("SELECT * FROM companies WHERE id=?", (cid,)).fetchone()
        if not company: continue
        period=find_period(db, cid, requested["period_type"], requested["fiscal_year"], requested["quarter"])
        mismatch=None
        if not period:
            period=latest_period(db, cid)
            mismatch=f"{requested['fiscal_year']} unavailable — latest available {period_label(period)}" if period else "No period available"
        if not period: continue
        metrics={}; valuation={}
        for metric in COMPARISON_METRICS:
            v=value_row(db, cid, period["id"], metric); metrics[metric]=None if not v else float(v["value"])
        for metric in VALUATION_METRICS:
            v=value_row(db, cid, period["id"], metric); valuation[metric]=None if not v else float(v["value"])
        companies.append({"company":dict(company),"period":dict(period),"period_label":period_label(period),"period_mismatch":mismatch,"metrics":metrics,"valuation":valuation,"valuation_period":period_label(period)})
    inference = comparison_inference(companies)
    return {"requested_period": requested, "companies": companies, "metrics": COMPARISON_METRICS, "valuation_metrics": VALUATION_METRICS, "inference": inference}

def comparison_inference(companies):
    if not companies: return "Analysis mode: Deterministic. Select companies with normalized financial data to compare fundamentals and valuation."
    def best(metric):
        vals=[(c["company"]["name"], c["metrics"].get(metric)) for c in companies if c["metrics"].get(metric) is not None]
        return max(vals, key=lambda x:x[1]) if vals else None
    parts=[]
    for metric,label in [("ebitda_margin","EBITDA margin"),("revenue_yoy_growth","revenue growth")]:
        b=best(metric)
        if b: parts.append(f"{b[0]} reports the highest {label} in the selected peer set")
    return "Analysis mode: Deterministic. " + ("; while ".join(parts) + ". No investment conclusion is implied." if parts else "Comparable metrics are limited for the selected companies; no investment conclusion is implied.")
