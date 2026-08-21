def metric_id(db, canonical):
    row = db.execute("SELECT id FROM metric_definitions WHERE canonical_metric=?", (canonical,)).fetchone()
    return row[0] if row else None

def value_row(db, company_id, period_id, canonical, basis="consolidated"):
    return db.execute("""SELECT fv.* FROM financial_values fv JOIN metric_definitions md ON md.id=fv.metric_id
        WHERE fv.company_id=? AND fv.period_id=? AND md.canonical_metric=? AND fv.reporting_basis=?
        ORDER BY CASE fv.source_type WHEN 'reported' THEN 0 ELSE 1 END LIMIT 1""", (company_id, period_id, canonical, basis)).fetchone()

def add_calc(db, company_id, period_id, canonical, value, formula, basis="consolidated"):
    if value is None or value_row(db, company_id, period_id, canonical, basis): return
    mid = metric_id(db, canonical)
    if not mid: return
    display = db.execute("SELECT display_name FROM metric_definitions WHERE id=?", (mid,)).fetchone()[0]
    db.execute("""INSERT INTO financial_values(company_id,metric_id,period_id,value,reporting_basis,source_type,formula,confidence,normalized_metric_name)
        VALUES(?,?,?,?,?,?,?,?,?)""", (company_id, mid, period_id, value, basis, "calculated", formula, 1.0, display))

def calculate_derived_metrics(db, company_id, period_id, basis="consolidated"):
    keys = ["revenue","ebitda","ebit","pat","operating_cash_flow","free_cash_flow","cash","total_debt","net_debt"]
    vals = {k: value_row(db, company_id, period_id, k, basis) for k in keys}
    rev = float(vals["revenue"]["value"]) if vals["revenue"] else None
    for src,target,formula in [("ebitda","ebitda_margin","ebitda / revenue"),("ebit","ebit_margin","ebit / revenue"),("pat","pat_margin","pat / revenue"),("free_cash_flow","fcf_margin","free_cash_flow / revenue")]:
        if rev and vals[src]: add_calc(db, company_id, period_id, target, float(vals[src]["value"])/rev, formula, basis)
    if vals["total_debt"] and vals["cash"]:
        add_calc(db, company_id, period_id, "net_debt", float(vals["total_debt"]["value"])-float(vals["cash"]["value"]), "total_debt - cash", basis)
    net_debt = value_row(db, company_id, period_id, "net_debt", basis)
    if net_debt and vals["ebitda"] and float(vals["ebitda"]["value"]):
        add_calc(db, company_id, period_id, "net_debt_to_ebitda", float(net_debt["value"])/float(vals["ebitda"]["value"]), "net_debt / ebitda", basis)

def _prior_annual(db, company_id, period):
    if not period["fiscal_year"].startswith("FY20"): return None
    prior_fy = "FY" + str(int(period["fiscal_year"][2:])-1)
    return db.execute("SELECT * FROM reporting_periods WHERE company_id=? AND period_type=? AND fiscal_year=? AND quarter IS ?", (company_id, period["period_type"], prior_fy, period["quarter"])).fetchone()

def _prior_quarter(db, company_id, period):
    if period["period_type"] != "quarterly" or not period["quarter"]: return None
    q = int(period["quarter"][1]); fy = int(period["fiscal_year"][2:])
    prior_q, prior_fy = (q - 1, fy) if q > 1 else (4, fy - 1)
    return db.execute("SELECT * FROM reporting_periods WHERE company_id=? AND period_type='quarterly' AND fiscal_year=? AND quarter=?", (company_id, f"FY{prior_fy}", f"Q{prior_q}")).fetchone()

def _calculate_growth_set(db, company_id, period_id, prior_period_id, suffix, formula_label, basis):
    mapping = {"revenue": f"revenue_{suffix}_growth", "ebitda": f"ebitda_{suffix}_growth", "ebit": f"ebit_{suffix}_growth", "pat": f"pat_{suffix}_growth", "eps": f"eps_{suffix}_growth", "free_cash_flow": f"free_cash_flow_{suffix}_growth"}
    for base, target in mapping.items():
        cur = value_row(db, company_id, period_id, base, basis); old = value_row(db, company_id, prior_period_id, base, basis)
        if cur and old and float(old["value"]):
            add_calc(db, company_id, period_id, target, (float(cur["value"])-float(old["value"]))/float(old["value"]), formula_label.replace("metric", base), basis)

def calculate_yoy_growth(db, company_id, period_id, basis="consolidated"):
    p = db.execute("SELECT * FROM reporting_periods WHERE id=?", (period_id,)).fetchone()
    prior = _prior_annual(db, company_id, p) if p else None
    if prior: _calculate_growth_set(db, company_id, period_id, prior["id"], "yoy", "(current metric - prior-year metric) / prior-year metric", basis)

def calculate_qoq_growth(db, company_id, period_id, basis="consolidated"):
    p = db.execute("SELECT * FROM reporting_periods WHERE id=?", (period_id,)).fetchone()
    prior = _prior_quarter(db, company_id, p) if p else None
    if prior: _calculate_growth_set(db, company_id, period_id, prior["id"], "qoq", "(current metric - prior-quarter metric) / prior-quarter metric", basis)
