UNIVERSAL_METRICS = [
    ("revenue", "Revenue", "income_statement", None),
    ("ebitda", "EBITDA", "income_statement", None),
    ("ebit", "EBIT", "income_statement", None),
    ("pat", "PAT", "income_statement", None),
    ("eps", "EPS", "income_statement", None),
    ("ebitda_margin", "EBITDA Margin", "margins", "ebitda / revenue"),
    ("ebit_margin", "EBIT Margin", "margins", "ebit / revenue"),
    ("pat_margin", "PAT Margin", "margins", "pat / revenue"),
    ("operating_cash_flow", "Operating Cash Flow", "cash_flow", None),
    ("free_cash_flow", "Free Cash Flow", "cash_flow", "operating_cash_flow - capex"),
    ("fcf_margin", "FCF Margin", "cash_flow", "free_cash_flow / revenue"),
    ("cash", "Cash", "balance_sheet", None),
    ("total_debt", "Total Debt", "balance_sheet", None),
    ("net_debt", "Net Debt", "balance_sheet", "total_debt - cash"),
    ("roe", "ROE", "returns", None),
    ("roic", "ROIC", "returns", None),
    ("book_value", "Book Value", "balance_sheet", None),
    ("shares_outstanding", "Shares Outstanding", "market_data", None),
    ("revenue_yoy_growth", "Revenue Growth YoY", "growth", "(current - prior_year) / prior_year"),
    ("ebitda_yoy_growth", "EBITDA Growth YoY", "growth", "(current - prior_year) / prior_year"),
    ("ebit_yoy_growth", "EBIT Growth YoY", "growth", "(current - prior_year) / prior_year"),
    ("pat_yoy_growth", "PAT Growth YoY", "growth", "(current - prior_year) / prior_year"),
    ("eps_yoy_growth", "EPS Growth YoY", "growth", "(current - prior_year) / prior_year"),
    ("free_cash_flow_yoy_growth", "FCF Growth YoY", "growth", "(current - prior_year) / prior_year"),
    ("revenue_qoq_growth", "Revenue Growth QoQ", "growth", "(current - prior_quarter) / prior_quarter"),
    ("ebitda_qoq_growth", "EBITDA Growth QoQ", "growth", "(current - prior_quarter) / prior_quarter"),
    ("ebit_qoq_growth", "EBIT Growth QoQ", "growth", "(current - prior_quarter) / prior_quarter"),
    ("pat_qoq_growth", "PAT Growth QoQ", "growth", "(current - prior_quarter) / prior_quarter"),
    ("eps_qoq_growth", "EPS Growth QoQ", "growth", "(current - prior_quarter) / prior_quarter"),
    ("free_cash_flow_qoq_growth", "FCF Growth QoQ", "growth", "(current - prior_quarter) / prior_quarter"),
    ("ebitda_margin_yoy_bps_change", "EBITDA Margin YoY Change", "growth", "(current margin - prior-year margin) * 10000"),
    ("ebit_margin_yoy_bps_change", "EBIT Margin YoY Change", "growth", "(current margin - prior-year margin) * 10000"),
    ("pat_margin_yoy_bps_change", "PAT Margin YoY Change", "growth", "(current margin - prior-year margin) * 10000"),
    ("fcf_margin_yoy_bps_change", "FCF Margin YoY Change", "growth", "(current margin - prior-year margin) * 10000"),
    ("ebitda_margin_qoq_bps_change", "EBITDA Margin QoQ Change", "growth", "(current margin - prior-quarter margin) * 10000"),
    ("ebit_margin_qoq_bps_change", "EBIT Margin QoQ Change", "growth", "(current margin - prior-quarter margin) * 10000"),
    ("pat_margin_qoq_bps_change", "PAT Margin QoQ Change", "growth", "(current margin - prior-quarter margin) * 10000"),
    ("fcf_margin_qoq_bps_change", "FCF Margin QoQ Change", "growth", "(current margin - prior-quarter margin) * 10000"),
    ("net_debt_to_ebitda", "Net Debt / EBITDA", "leverage", "net_debt / ebitda"),
    ("p_e", "P/E", "valuation", "market_cap / pat"),
    ("ev_ebitda", "EV/EBITDA", "valuation", "enterprise_value / ebitda"),
    ("ev_ebit", "EV/EBIT", "valuation", "enterprise_value / ebit"),
    ("ev_sales", "EV/Sales", "valuation", "enterprise_value / revenue"),
    ("p_b", "P/B", "valuation", "market_cap / book_value"),
    ("fcf_yield", "FCF Yield", "valuation", "free_cash_flow / market_cap"),
]
LABEL_MAP = {
    "revenue from operations": "revenue", "net revenue": "revenue", "sales": "revenue", "total revenue": "revenue",
    "income from operations": "revenue", "operating revenue": "revenue", "revenue": "revenue",
    "net sales": "revenue", "total net sales": "revenue",
    "ebitda": "ebitda", "operating ebitda": "ebitda", "adjusted ebitda": "ebitda", "ebitda excluding sbc": "ebitda",
    "ebit": "ebit", "operating profit": "ebit", "profit before interest and tax": "ebit", "operating income": "ebit",
    "pat": "pat", "profit after tax": "pat", "net income": "pat", "net profit after tax": "pat", "net profit": "pat",
    "profit for the year": "pat", "profit for the period": "pat", "profit attributable to owners": "pat",
    "eps": "eps", "earnings per share": "eps", "basic eps": "eps", "diluted eps": "eps",
    "operating cash flow": "operating_cash_flow", "cfo": "operating_cash_flow",
    "cash flow from operating activities": "operating_cash_flow", "net cash from operating activities": "operating_cash_flow",
    "cash generated from operations": "operating_cash_flow",
    "free cash flow": "free_cash_flow", "fcf": "free_cash_flow",
    "cash": "cash", "cash and cash equivalents": "cash", "cash and bank balances": "cash",
    "total debt": "total_debt", "debt": "total_debt", "total borrowings": "total_debt", "gross debt": "total_debt",
    "roe": "roe", "roic": "roic",
    "book value": "book_value", "net worth": "book_value", "shareholders equity": "book_value", "total equity": "book_value",
    "shares outstanding": "shares_outstanding", "weighted average shares outstanding": "shares_outstanding", "number of shares": "shares_outstanding",
}

def normalize_label(label: str) -> str | None:
    cleaned = " ".join(label.strip().lower().replace("\u2019", "").replace("'", "").rstrip(":").split())
    if cleaned in LABEL_MAP:
        return LABEL_MAP[cleaned]
    # Best-effort fallback for real-world row labels that aren't an exact fixture
    # match, e.g. "Revenue from operations (net)" or "Total Income\u00b9": try the
    # longest known phrase that's fully contained in the cleaned label, longest
    # first so a specific phrase (e.g. "total income from operations") wins over
    # a shorter one (e.g. "total income") when both would match.
    for key in sorted(LABEL_MAP, key=len, reverse=True):
        if key in cleaned:
            return LABEL_MAP[key]
    return None
