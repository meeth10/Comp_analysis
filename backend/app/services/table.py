def financial_table(db, company_id):
    rows = db.execute("""SELECT fv.*, md.display_name, md.canonical_metric, s.page_number, s.table_reference, s.source_text, s.extraction_confidence, d.file_name document_name
        FROM financial_values fv JOIN metric_definitions md ON md.id=fv.metric_id
        LEFT JOIN sources s ON s.id=fv.source_id LEFT JOIN documents d ON d.id=s.document_id
        WHERE fv.company_id=? ORDER BY fv.period_id, md.category, md.display_name""", (company_id,)).fetchall()
    out=[]
    for r in rows:
        out.append({
            "metric":r["display_name"],"canonical_metric":r["canonical_metric"],"value":float(r["value"]),
            "reported_value": None if r["reported_value"] is None else float(r["reported_value"]), "reported_unit": r["reported_unit"],
            "normalized_value": None if r["normalized_value"] is None else float(r["normalized_value"]), "normalized_unit": r["normalized_unit"],
            "currency":r["currency"],"native_currency":r["native_currency"],"unit":r["unit"],"reporting_basis":r["reporting_basis"],"source_type":r["source_type"],"formula":r["formula"],"confidence":r["confidence"],
            "original_metric_name": r["original_metric_name"], "normalization_notes": r["normalization_notes"], "adjustment_notes": r["adjustment_notes"],
            "source": None if not r["document_name"] else {"document_name":r["document_name"],"page_number":r["page_number"],"table_reference":r["table_reference"],"source_text":r["source_text"],"extraction_confidence":r["extraction_confidence"]}
        })
        out.append({"metric":r["display_name"],"canonical_metric":r["canonical_metric"],"value":float(r["value"]),"currency":r["currency"],"unit":r["unit"],"reporting_basis":r["reporting_basis"],"source_type":r["source_type"],"formula":r["formula"],"confidence":r["confidence"],"source": None if not r["document_name"] else {"document_name":r["document_name"],"page_number":r["page_number"],"table_reference":r["table_reference"],"source_text":r["source_text"],"extraction_confidence":r["extraction_confidence"]}})
    return out
