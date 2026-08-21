from backend.app.services.periods import normalize_period


def test_period_normalization_fy_short_form_and_quarter():
    p = normalize_period("Company: TCS\nTicker: TCS.NS\nQ1 FY26\nCurrency: INR")
    assert (p["fiscal_year"], p["quarter"], p["period_type"]) == ("FY2026", "Q1", "quarterly")


def test_period_normalization_common_forms():
    assert normalize_period("FY 2025")["fiscal_year"] == "FY2025"
    assert normalize_period("FY2024-25")["fiscal_year"] == "FY2025"
    p = normalize_period("Quarter ended June 30, 2026")
    assert (p["period_type"], p["quarter"], p["fiscal_year"], p["end_date"]) == ("quarterly", "Q2", "FY2026", "2026-06-30")
    y = normalize_period("Year ended March 31, 2025")
    assert (y["period_type"], y["fiscal_year"], y["end_date"]) == ("annual", "FY2025", "2025-03-31")
from backend.app.services.pdf_ingestion import identify

def test_period_normalization_fy_short_form_and_quarter():
    assert identify("Company: TCS\nTicker: TCS.NS\nQ1 FY26\nCurrency: INR", "x.pdf")[2:4] == ("FY2026", "Q1")
