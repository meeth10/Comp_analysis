UNIT_FACTORS = {
    None: 1.0, "": 1.0, "ones": 1.0, "unit": 1.0, "units": 1.0, "absolute": 1.0,
    "thousand": 1_000.0, "thousands": 1_000.0, "'000": 1_000.0, "k": 1_000.0,
    "lakh": 100_000.0, "lakhs": 100_000.0, "lac": 100_000.0, "lacs": 100_000.0,
    "crore": 10_000_000.0, "crores": 10_000_000.0, "cr": 10_000_000.0,
    "million": 1_000_000.0, "millions": 1_000_000.0, "mn": 1_000_000.0, "m": 1_000_000.0,
    "billion": 1_000_000_000.0, "billions": 1_000_000_000.0, "bn": 1_000_000_000.0, "b": 1_000_000_000.0,
    "trillion": 1_000_000_000_000.0, "trillions": 1_000_000_000_000.0, "tn": 1_000_000_000_000.0,
    "%": 1.0, "percent": 1.0,
}
PERCENT_METRICS = {"ebitda_margin","ebit_margin","pat_margin","fcf_margin","roe","roic","revenue_yoy_growth","ebitda_yoy_growth","ebit_yoy_growth","pat_yoy_growth","eps_yoy_growth","free_cash_flow_yoy_growth","revenue_qoq_growth","ebitda_qoq_growth","ebit_qoq_growth","pat_qoq_growth","eps_qoq_growth","free_cash_flow_qoq_growth","fcf_yield"}
PER_SHARE_METRICS = {"eps"}

def unit_factor(unit: str | None) -> float:
    return UNIT_FACTORS.get((unit or "").strip().lower(), 1.0)

def normalize_value(value: float, unit: str | None, canonical_metric: str | None = None) -> tuple[float, str]:
    if canonical_metric in PERCENT_METRICS or canonical_metric in PER_SHARE_METRICS:
        return float(value), unit or "units"
    return float(value) * unit_factor(unit), "ones"

def normalize_market_value(value: float | None, unit: str | None) -> float | None:
    if value is None: return None
    return float(value) * unit_factor(unit)

import re

# Currency symbol / code -> ISO code. Symbols that are ambiguous on their own
# ($ alone could be many currencies) are intentionally excluded; require an
# explicit code (US$, USD) instead of guessing from a bare "$".
_CURRENCY_MAP = {
    "₹": "INR", "rs.": "INR", "rs": "INR", "inr": "INR",
    "us$": "USD", "usd": "USD", "u.s.$": "USD",
    "€": "EUR", "eur": "EUR",
    "£": "GBP", "gbp": "GBP",
    "¥": "JPY", "jpy": "JPY",
    "s$": "SGD", "sgd": "SGD",
    "a$": "AUD", "aud": "AUD",
}
_UNIT_WORD = r"(thousands?|'000|lakhs?|lacs?|crores?|millions?|mn|billions?|bn|trillions?|tn)"
# "₹ in crores", "(Rs. in Lakhs)", "INR million", "US$ million", "USD billions", "€ million" ...
_COMBINED_PATTERNS = [
    re.compile(rf"(₹|rs\.?|inr|us\$|usd|u\.s\.\$|€|eur|£|gbp|¥|jpy|s\$|sgd|a\$|aud)\s*(?:in\s*)?{_UNIT_WORD}", re.I),
    re.compile(rf"{_UNIT_WORD}\s*(?:of\s*)?(₹|rs\.?|inr|us\$|usd|€|eur|£|gbp)", re.I),
]
_UNIT_ONLY_PATTERN = re.compile(rf"\bin\s*{_UNIT_WORD}\b|\({_UNIT_WORD}\)|\b{_UNIT_WORD}\b\s*(?:only)?\s*$", re.I | re.M)
_CURRENCY_ONLY_PATTERN = re.compile(r"₹|\brs\.?\b|\binr\b|\bus\$|\busd\b|€|\beur\b|£|\bgbp\b", re.I)

def sniff_currency_and_unit(text: str, explicit_currency: str | None = None, explicit_unit: str | None = None) -> tuple[str | None, str | None, bool, bool]:
    """Infer (currency, unit) from free-form document text.

    Prefers explicit values (e.g. from a structured "Currency: INR" field, kept
    for backward compatibility with deterministic fixtures) but otherwise sniffs
    common real-world phrasing such as "\u20b9 in crores", "Rs. in Lakhs",
    "INR million", "US$ million", "(\u20ac million)". Returns a fourth/fifth
    boolean pair indicating whether currency/unit could NOT be confidently
    determined at all (explicit, sniffed, or defaulted) so the caller can raise
    a "review required" validation instead of silently guessing.
    """
    currency = explicit_currency
    unit = explicit_unit
    currency_uncertain = currency is None
    unit_uncertain = unit is None
    if currency and unit:
        return currency, unit, False, False
    # The most specific (currency+unit combined) phrasing is searched across the
    # WHOLE document: real documents often state it once, right next to the
    # financial tables (which can be many pages in), not near the very top.
    # The looser single-token fallbacks stay windowed to the head, since a bare
    # currency symbol or unit word deep in unrelated prose is a much likelier
    # false positive than a specific "\u20b9 in crore"-style phrase anywhere.
    head = text[:4000]
    for pattern in _COMBINED_PATTERNS:
        m = pattern.search(text)
        if m:
            groups = [g for g in m.groups() if g]
            sym = next((g for g in groups if g.lower() in _CURRENCY_MAP), None)
            word = next((g for g in groups if g.lower() not in _CURRENCY_MAP), None)
            if not currency and sym:
                currency = _CURRENCY_MAP.get(sym.lower())
                currency_uncertain = currency is None
            if not unit and word:
                unit = word.lower()
                unit_uncertain = False
            if currency and unit:
                return currency, unit, False, False
    if not currency:
        m = _CURRENCY_ONLY_PATTERN.search(head)
        if m:
            currency = _CURRENCY_MAP.get(m.group(0).lower())
            currency_uncertain = currency is None
    if not currency and re.search(r"\$", head):
        # A bare "$" with no qualifying code (US$, CAD, A$, ...) is ambiguous in
        # principle, but the overwhelming majority of English-language financial
        # statements that use it mean USD -- treat it as USD but keep
        # currency_uncertain True so the caller can flag it for a human to
        # confirm this isn't AUD/CAD/SGD/HKD, which are the realistic alternatives.
        currency = "USD"
        currency_uncertain = True
    if not unit:
        m = _UNIT_ONLY_PATTERN.search(head)
        if m:
            word = next((g for g in m.groups() if g), None)
            if word:
                unit = word.lower()
                unit_uncertain = False
    return currency, unit, currency_uncertain, unit_uncertain
