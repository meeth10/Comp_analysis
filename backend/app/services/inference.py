from backend.app.services.calculations import numeric_value

def build_company_inference(db, company_id, period_id, provider_name: str | None = None) -> str:
    mode = provider_name or "Deterministic"
    rows = db.execute("""SELECT md.canonical_metric, fv.value, fv.normalized_value FROM financial_values fv JOIN metric_definitions md ON md.id=fv.metric_id WHERE fv.company_id=? AND fv.period_id=?""", (company_id, period_id)).fetchall()
    d={r["canonical_metric"]: numeric_value(r) for r in rows}; parts=[]
    if "revenue_yoy_growth" in d: parts.append(f"Revenue increased {d['revenue_yoy_growth']:.1%} YoY")
    if "revenue_qoq_growth" in d: parts.append(f"Revenue increased {d['revenue_qoq_growth']:.1%} QoQ")
    if "ebitda_margin" in d: parts.append(f"EBITDA margin was {d['ebitda_margin']:.1%}")
    if "pat_margin" in d: parts.append(f"PAT margin was {d['pat_margin']:.1%}")
    prefix = f"Analysis mode: {mode}. "
    if not parts:
        return prefix + "The uploaded document produced normalized financial values, but there is not enough comparable history to explain changes. The uploaded documents do not provide sufficient detail to attribute drivers."
    return prefix + "; ".join(parts) + ". The uploaded documents do not provide sufficient detail to attribute the change beyond the reported metrics. No investment conclusion is implied."
def build_company_inference(db, company_id, period_id):
    rows = db.execute("""SELECT md.canonical_metric, fv.value FROM financial_values fv JOIN metric_definitions md ON md.id=fv.metric_id WHERE fv.company_id=? AND fv.period_id=?""", (company_id, period_id)).fetchall()
    d={r["canonical_metric"]: float(r["value"]) for r in rows}; parts=[]
    if "revenue_yoy_growth" in d: parts.append(f"Revenue increased {d['revenue_yoy_growth']:.1%} YoY")
    if "ebitda_margin" in d: parts.append(f"EBITDA margin was {d['ebitda_margin']:.1%}")
    if "pat_margin" in d: parts.append(f"PAT margin was {d['pat_margin']:.1%}")
    if not parts: return "The uploaded document produced normalized financial values, but there is not enough comparable history to explain changes. The uploaded documents do not provide sufficient detail to attribute drivers."
    return "; ".join(parts) + ". The uploaded documents do not provide sufficient detail to attribute the change beyond the reported metrics."
