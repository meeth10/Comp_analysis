from backend.app.services.calculations import value_row, add_calc

def latest_market_data(db, company_id):
    return db.execute("SELECT * FROM market_data WHERE company_id=? ORDER BY timestamp DESC, id DESC LIMIT 1", (company_id,)).fetchone()

def calculate_relative_valuation(db, company_id, period_id, basis="consolidated"):
    market = latest_market_data(db, company_id)
    if not market: return
    market_cap = market["market_cap"]
    enterprise_value = market["enterprise_value"]
    pat = value_row(db, company_id, period_id, "pat", basis)
    ebitda = value_row(db, company_id, period_id, "ebitda", basis)
    ebit = value_row(db, company_id, period_id, "ebit", basis)
    revenue = value_row(db, company_id, period_id, "revenue", basis)
    fcf = value_row(db, company_id, period_id, "free_cash_flow", basis)
    book = value_row(db, company_id, period_id, "book_value", basis)
    if market_cap and pat and float(pat["value"]): add_calc(db, company_id, period_id, "p_e", float(market_cap)/float(pat["value"]), "market_cap / pat", basis)
    if enterprise_value and ebitda and float(ebitda["value"]): add_calc(db, company_id, period_id, "ev_ebitda", float(enterprise_value)/float(ebitda["value"]), "enterprise_value / ebitda", basis)
    if enterprise_value and ebit and float(ebit["value"]): add_calc(db, company_id, period_id, "ev_ebit", float(enterprise_value)/float(ebit["value"]), "enterprise_value / ebit", basis)
    if enterprise_value and revenue and float(revenue["value"]): add_calc(db, company_id, period_id, "ev_sales", float(enterprise_value)/float(revenue["value"]), "enterprise_value / revenue", basis)
    if market_cap and book and float(book["value"]): add_calc(db, company_id, period_id, "p_b", float(market_cap)/float(book["value"]), "market_cap / book_value", basis)
    if market_cap and fcf: add_calc(db, company_id, period_id, "fcf_yield", float(fcf["value"])/float(market_cap), "free_cash_flow / market_cap", basis)
