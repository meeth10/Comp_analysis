from __future__ import annotations
from datetime import date
import calendar, re
MONTHS = {m.lower(): i for i, m in enumerate(calendar.month_name) if m}

def _fy_from_year_end(d: date) -> str:
    # V1 convention: fiscal year label is the calendar year in which the period ends.
    return f"FY{d.year}"

def _quarter_from_month(month: int) -> str:
    return f"Q{((month - 1)//3) + 1}"

def normalize_period(text: str) -> dict:
    t = text.replace("\n", " ")
    q = None; fy = None; ptype = "annual"; end_date = None; reporting_date = None
    qmatch = re.search(r"\b(Q[1-4])\s*(?:FY\s*)?(20\d{2}|\d{2})\b", t, re.I) or re.search(r"\b(Q[1-4])\b", t, re.I)
    if qmatch:
        q = qmatch.group(1).upper(); ptype = "quarterly"
        if qmatch.lastindex and qmatch.lastindex >= 2 and qmatch.group(2):
            y = qmatch.group(2); fy = f"FY{y if len(y)==4 else '20'+y}"
    fy_range = re.search(r"\bFY\s*(20)?(\d{2})\s*[-/]\s*(\d{2})\b", t, re.I)
    if fy_range:
        fy = f"FY20{fy_range.group(3)}"
    if not fy:
        fymatch = re.search(r"\bFY\s*(20\d{2}|\d{2})\b", t, re.I)
        if fymatch:
            y=fymatch.group(1); fy=f"FY{y if len(y)==4 else '20'+y}"
    date_match = re.search(r"(?:year|quarter|three months) ended\s+([A-Za-z]+)\s+(\d{1,2}),\s*(20\d{2})", t, re.I)
    if date_match:
        month = MONTHS[date_match.group(1).lower()]
        end_date = date(int(date_match.group(3)), month, int(date_match.group(2))).isoformat()
        reporting_date = end_date
        fy = fy or _fy_from_year_end(date(int(date_match.group(3)), month, int(date_match.group(2))))
        if "quarter" in date_match.group(0).lower() or "three months" in date_match.group(0).lower():
            ptype = "quarterly"; q = q or _quarter_from_month(month)
    if not fy: fy = "FY2025"
    return {"period_type": ptype, "fiscal_year": fy, "quarter": q, "start_date": None, "end_date": end_date, "reporting_date": reporting_date}
