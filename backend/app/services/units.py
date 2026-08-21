UNIT_FACTORS = {
    None: 1.0, "": 1.0, "ones": 1.0, "unit": 1.0, "units": 1.0,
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
