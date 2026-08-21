from backend.app.services.calculations import value_row

COMPARISON_METRICS = ["revenue_yoy_growth","ebitda_yoy_growth","pat_yoy_growth","eps_yoy_growth","ebitda_margin","ebit_margin","pat_margin","roe","roic","free_cash_flow","fcf_margin","net_debt","net_debt_to_ebitda"]
VALUATION_METRICS = ["p_e","ev_ebitda","ev_ebit","ev_sales","p_b","fcf_yield"]

def latest_period(db, company_id):
    return db.execute("SELECT * FROM reporting_periods WHERE company_id=? ORDER BY fiscal_year DESC, COALESCE(quarter,'') DESC LIMIT 1", (company_id,)).fetchone()

def company_list(db):
    return [dict(r) for r in db.execute("SELECT id,name,ticker,sector FROM companies ORDER BY name").fetchall()]

def document_list(db):
    return [dict(r) for r in db.execute("SELECT d.*, c.name company_name FROM documents d LEFT JOIN companies c ON c.id=d.company_id ORDER BY d.id DESC").fetchall()]

def validation_list(db, company_id=None):
    if company_id:
        return [dict(r) for r in db.execute("SELECT * FROM validation_events WHERE company_id=? ORDER BY id DESC", (company_id,)).fetchall()]
    return [dict(r) for r in db.execute("SELECT * FROM validation_events ORDER BY id DESC").fetchall()]

def build_comparison(db, company_ids):
    companies=[]
    for cid in company_ids:
        company=db.execute("SELECT * FROM companies WHERE id=?", (cid,)).fetchone()
        period=latest_period(db, cid)
        if not company or not period: continue
        metrics={}
        valuation={}
        for metric in COMPARISON_METRICS:
            v=value_row(db, cid, period["id"], metric)
            metrics[metric]=None if not v else float(v["value"])
        for metric in VALUATION_METRICS:
            v=value_row(db, cid, period["id"], metric)
            valuation[metric]=None if not v else float(v["value"])
        companies.append({"company":dict(company),"period":dict(period),"metrics":metrics,"valuation":valuation})
    inference = comparison_inference(companies)
    return {"companies": companies, "metrics": COMPARISON_METRICS, "valuation_metrics": VALUATION_METRICS, "inference": inference}

def comparison_inference(companies):
    if not companies: return "Select companies with normalized financial data to compare fundamentals and valuation."
    def best(metric):
        vals=[(c["company"]["name"], c["metrics"].get(metric)) for c in companies if c["metrics"].get(metric) is not None]
        return max(vals, key=lambda x:x[1]) if vals else None
    parts=[]
    for metric,label in [("ebitda_margin","EBITDA margin"),("revenue_yoy_growth","revenue growth")]:
        b=best(metric)
        if b: parts.append(f"{b[0]} reports the highest {label} in the selected peer set")
    return "; while ".join(parts) + ". No investment conclusion is implied." if parts else "Comparable metrics are limited for the selected companies; no investment conclusion is implied."
