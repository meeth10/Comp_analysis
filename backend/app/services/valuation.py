from backend.app.services.calculations import value_row, add_calc, numeric_value
from backend.app.services.units import normalize_market_value
from backend.app.services.validation import add_validation

def latest_market_data(db, company_id):
    return db.execute("SELECT * FROM market_data WHERE company_id=? ORDER BY timestamp DESC, id DESC LIMIT 1", (company_id,)).fetchone()

def _market_amount(market, key):
    return normalize_market_value(market[key], market["unit"] if "unit" in market.keys() else None)

def _valid(row):
    return row is not None and numeric_value(row) is not None and numeric_value(row) > 0

def _same_currency_or_warn(db, company_id, period_id, market, row, metric):
    financial_currency = row["native_currency"] if "native_currency" in row.keys() and row["native_currency"] else row["currency"]
    market_currency = market["currency"]
    if financial_currency and market_currency and financial_currency != market_currency:
        add_validation(db, company_id, period_id, f"Valuation {metric} unavailable: market data currency {market_currency} differs from financial currency {financial_currency}; FX normalization required.", metric)
        return False
    return True

def _calc_ratio(db, company_id, period_id, canonical, numerator, denom_row, formula, market, basis):
    if numerator is None or not _valid(denom_row): return
    if not _same_currency_or_warn(db, company_id, period_id, market, denom_row, canonical): return
    add_calc(db, company_id, period_id, canonical, float(numerator)/numeric_value(denom_row), formula, basis)

def calculate_relative_valuation(db, company_id, period_id, basis="consolidated"):
    market = latest_market_data(db, company_id)
    if not market: return
    market_cap = _market_amount(market, "market_cap")
    enterprise_value = _market_amount(market, "enterprise_value")
    pat = value_row(db, company_id, period_id, "pat", basis)
    ebitda = value_row(db, company_id, period_id, "ebitda", basis)
    ebit = value_row(db, company_id, period_id, "ebit", basis)
    revenue = value_row(db, company_id, period_id, "revenue", basis)
    fcf = value_row(db, company_id, period_id, "free_cash_flow", basis)
    book = value_row(db, company_id, period_id, "book_value", basis)
    _calc_ratio(db, company_id, period_id, "p_e", market_cap, pat, "market_cap / pat", market, basis)
    _calc_ratio(db, company_id, period_id, "ev_ebitda", enterprise_value, ebitda, "enterprise_value / ebitda", market, basis)
    _calc_ratio(db, company_id, period_id, "ev_ebit", enterprise_value, ebit, "enterprise_value / ebit", market, basis)
    _calc_ratio(db, company_id, period_id, "ev_sales", enterprise_value, revenue, "enterprise_value / revenue", market, basis)
    _calc_ratio(db, company_id, period_id, "p_b", market_cap, book, "market_cap / book_value", market, basis)
    if market_cap is not None and fcf is not None and _same_currency_or_warn(db, company_id, period_id, market, fcf, "fcf_yield"):
        add_calc(db, company_id, period_id, "fcf_yield", numeric_value(fcf)/float(market_cap), "free_cash_flow / market_cap", basis)
