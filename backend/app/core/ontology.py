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
    ("revenue_yoy_growth", "Revenue Growth YoY", "growth", "(current - prior_year) / prior_year"),
]
LABEL_MAP = {
    "revenue from operations": "revenue", "net revenue": "revenue", "sales": "revenue", "total revenue": "revenue", "revenue": "revenue",
    "ebitda": "ebitda", "operating ebitda": "ebitda", "adjusted ebitda": "ebitda",
    "ebit": "ebit", "operating profit": "ebit",
    "pat": "pat", "profit after tax": "pat", "net income": "pat",
    "eps": "eps", "earnings per share": "eps",
    "operating cash flow": "operating_cash_flow", "cfo": "operating_cash_flow",
    "free cash flow": "free_cash_flow", "fcf": "free_cash_flow",
    "cash": "cash", "cash and cash equivalents": "cash",
    "total debt": "total_debt", "debt": "total_debt",
    "roe": "roe", "roic": "roic",
}

def normalize_label(label: str) -> str | None:
    return LABEL_MAP.get(label.strip().lower())
