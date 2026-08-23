"""Interprets raw table grids (ExtractedTable.rows) as financial facts.

Real financial statements almost always look like:

    Particulars                     FY25       FY24
    Revenue from operations         261,000    240,000
    EBITDA                           66,300     60,000

i.e. one header row naming a period per column, then one row per metric.
This module locates the header row, resolves each column to a period via the
existing normalize_period() parser, and reads each metric/period cell as its
own CandidateFact -- crucially including the PRIOR-period column, since real
statements almost universally show two periods side by side. Capturing both
means YoY/QoQ can be calculated even from a single uploaded document.
"""
from __future__ import annotations
import re
from backend.app.services.document_pipeline import ExtractedTable, CandidateFact
from backend.app.services.periods import normalize_period

_NUMERIC = re.compile(r"^\(?-?[\d,]+\.?\d*\)?%?$")
_PERIOD_HINT = re.compile(r"\bFY\s?\d{2,4}\b|\bQ[1-4]\b|\b[A-Za-z]+\s+\d{1,2},\s*20\d{2}\b|\b20\d{2}\b|\bended\b", re.I)
_QUARTERLY_HINT = re.compile(r"three months ended|quarter ended|nine months ended|six months ended", re.I)
_ANNUAL_HINT = re.compile(r"year ended|twelve months ended", re.I)

def _parse_number(cell: str | None) -> float | None:
    if not cell:
        return None
    s = cell.strip().replace(",", "").replace("\u2013", "-").replace("\u2014", "-")
    if not _NUMERIC.match(s):
        return None
    negative = s.startswith("(") and s.endswith(")")
    s = s.strip("()")
    if not s or s in ("-", "."):
        return None
    try:
        value = float(s.rstrip("%"))
    except ValueError:
        return None
    if s.endswith("%"):
        value /= 100
    return -value if negative else value

def _period_hint_count(row: list[str | None]) -> int:
    return sum(1 for c in row[1:] if c and _PERIOD_HINT.search(c))

def _table_period_type_hint(table: ExtractedTable) -> str | None:
    # A comparative table often states "Three months ended"/"Year ended" once,
    # as a spanning caption line ABOVE the table (context_text) or its own row
    # within the table, rather than repeating it in every column header cell.
    combined = table.caption + " " + table.context_text + " " + " ".join(" ".join(c for c in row if c) for row in table.rows[:6])
    if _QUARTERLY_HINT.search(combined):
        return "quarterly"
    if _ANNUAL_HINT.search(combined):
        return "annual"
    return None

def _resolve_columns(header_row: list[str | None], hint: str | None) -> dict[int, dict]:
    columns = {}
    for idx, cell in enumerate(header_row):
        if idx == 0 or not cell or not _PERIOD_HINT.search(cell):
            continue
        columns[idx] = normalize_period(cell, period_type_hint=hint)
    return columns

_SECTION_EPS_HINT = re.compile(r"earnings per share|per share amounts", re.I)

def extract_table_facts(tables: list[ExtractedTable]) -> list[CandidateFact]:
    facts: list[CandidateFact] = []
    for table in tables:
        # The true period-header row is the one with the MOST period-hint cells
        # among the first few rows, not just the first row that has any hint at
        # all -- a spanning caption row ("Three months ended") can itself match
        # the "ended" hint with only one cell and would otherwise be picked over
        # the real per-column date row beneath it.
        candidates = [(i, _period_hint_count(row)) for i, row in enumerate(table.rows[:5])]
        candidates = [(i, n) for i, n in candidates if n > 0]
        if not candidates:
            continue
        header_idx = max(candidates, key=lambda pair: pair[1])[0]
        hint = _table_period_type_hint(table)
        columns = _resolve_columns(table.rows[header_idx], hint)
        if not columns:
            continue
        basis = None
        if table.caption:
            basis = "standalone" if table.caption.lower().startswith("standalone") else "consolidated"
        current_section = ""
        for row in table.rows[header_idx + 1:]:
            if not row or not row[0]:
                continue
            label = row[0].strip()
            if not label:
                continue
            values_in_row = [c for c in row[1:] if _parse_number(c) is not None]
            if not values_in_row:
                # A label-only row inside a statement table is a section heading
                # ("Earnings per share:", "Operating activities:"), not a fact --
                # remember it so a bare "Basic"/"Diluted" row underneath it can
                # still be resolved to the metric the section implies.
                current_section = label.lower()
                continue
            effective_label = label
            if label.lower() in ("basic", "diluted") and _SECTION_EPS_HINT.search(current_section):
                effective_label = "eps"
            for col_idx, period in columns.items():
                if col_idx >= len(row):
                    continue
                value = _parse_number(row[col_idx])
                if value is None:
                    continue
                facts.append(CandidateFact(
                    label=effective_label,
                    value=value,
                    page_number=table.page_number,
                    source_text=f"{label} | {table.rows[header_idx][col_idx]}: {row[col_idx]}",
                    confidence=0.85,
                    period=period,
                    basis=basis,
                ))
    return facts
