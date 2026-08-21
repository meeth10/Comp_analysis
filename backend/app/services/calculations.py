def metric_id(db, canonical):
    return db.execute("SELECT id FROM metric_definitions WHERE canonical_metric=?", (canonical,)).fetchone()[0]

def value_row(db, company_id, period_id, canonical, basis="consolidated"):
    return db.execute("""SELECT fv.* FROM financial_values fv JOIN metric_definitions md ON md.id=fv.metric_id
        WHERE fv.company_id=? AND fv.period_id=? AND md.canonical_metric=? AND fv.reporting_basis=?
        ORDER BY CASE fv.source_type WHEN 'reported' THEN 0 ELSE 1 END LIMIT 1""", (company_id, period_id, canonical, basis)).fetchone()

def add_calc(db, company_id, period_id, canonical, value, formula, basis="consolidated"):
    if value_row(db, company_id, period_id, canonical, basis): return
    mid = metric_id(db, canonical)
    display = db.execute("SELECT display_name FROM metric_definitions WHERE id=?", (mid,)).fetchone()[0]
    db.execute("""INSERT INTO financial_values(company_id,metric_id,period_id,value,reporting_basis,source_type,formula,confidence,normalized_metric_name)
        VALUES(?,?,?,?,?,?,?,?,?)""", (company_id, mid, period_id, value, basis, "calculated", formula, 1.0, display))

def calculate_derived_metrics(db, company_id, period_id, basis="consolidated"):
    vals = {k: value_row(db, company_id, period_id, k, basis) for k in ["revenue","ebitda","ebit","pat","operating_cash_flow","free_cash_flow","cash","total_debt"]}
    rev = float(vals["revenue"]["value"]) if vals["revenue"] else None
    for src,target,formula in [("ebitda","ebitda_margin","ebitda / revenue"),("ebit","ebit_margin","ebit / revenue"),("pat","pat_margin","pat / revenue"),("free_cash_flow","fcf_margin","free_cash_flow / revenue")]:
        if rev and vals[src]: add_calc(db, company_id, period_id, target, float(vals[src]["value"])/rev, formula, basis)
    if vals["total_debt"] and vals["cash"]:
        add_calc(db, company_id, period_id, "net_debt", float(vals["total_debt"]["value"])-float(vals["cash"]["value"]), "total_debt - cash", basis)

def calculate_yoy_growth(db, company_id, period_id, basis="consolidated"):
    p = db.execute("SELECT * FROM reporting_periods WHERE id=?", (period_id,)).fetchone()
    if not p or not p["fiscal_year"].startswith("FY20"): return
    prior_fy = "FY" + str(int(p["fiscal_year"][2:])-1)
    prior = db.execute("SELECT * FROM reporting_periods WHERE company_id=? AND period_type=? AND fiscal_year=? AND quarter IS ?", (company_id, p["period_type"], prior_fy, p["quarter"])).fetchone()
    if not prior: return
    cur = value_row(db, company_id, period_id, "revenue", basis); old = value_row(db, company_id, prior["id"], "revenue", basis)
    if cur and old and float(old["value"]): add_calc(db, company_id, period_id, "revenue_yoy_growth", (float(cur["value"])-float(old["value"]))/float(old["value"]), "(current revenue - prior-year revenue) / prior-year revenue", basis)
