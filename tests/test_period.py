from backend.app.services.pdf_ingestion import identify

def test_period_normalization_fy_short_form_and_quarter():
    assert identify("Company: TCS\nTicker: TCS.NS\nQ1 FY26\nCurrency: INR", "x.pdf")[2:4] == ("FY2026", "Q1")
