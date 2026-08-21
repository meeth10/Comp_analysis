def add_validation(db, company_id, period_id, message, metric=None, severity="warning"):
    db.execute("INSERT INTO validation_events(company_id,period_id,severity,message,metric) VALUES(?,?,?,?,?)", (company_id, period_id, severity, message, metric))

def validate_document_context(db, company_id, period_id, currency, unit, basis, text):
    if "standalone" in text.lower() and "consolidated" in text.lower():
        add_validation(db, company_id, period_id, "Consolidated and standalone statements both detected; consolidated selected by default.", None)
    previous = db.execute("SELECT currency, unit FROM documents WHERE company_id=? AND id < (SELECT MAX(id) FROM documents WHERE company_id=?) ORDER BY id DESC LIMIT 1", (company_id, company_id)).fetchone()
    if previous:
        if previous["currency"] and currency and previous["currency"] != currency:
            add_validation(db, company_id, period_id, f"Currency changed between documents from {previous['currency']} to {currency}.", None)
        if previous["unit"] and unit and previous["unit"].lower() != unit.lower():
            add_validation(db, company_id, period_id, f"Units changed from {previous['unit']} to {unit}.", None)

def validate_metric_definitions(db, company_id, period_id):
    rows = db.execute("""SELECT fv.original_metric_name, fv.adjustment_notes, md.canonical_metric FROM financial_values fv
        JOIN metric_definitions md ON md.id=fv.metric_id WHERE fv.company_id=? AND fv.period_id=?""", (company_id, period_id)).fetchall()
    for r in rows:
        if r["adjustment_notes"]:
            add_validation(db, company_id, period_id, f"{r['original_metric_name']} may not be comparable to unadjusted {r['canonical_metric']}.", r["canonical_metric"])
