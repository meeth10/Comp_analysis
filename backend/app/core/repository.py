import sqlite3
from pathlib import Path

SCHEMA_PATH = Path(__file__).resolve().parents[3] / "database" / "schema.sql"

MIGRATIONS = {
    "documents": {"file_hash": "TEXT"},
    "financial_values": {
        "reported_value": "NUMERIC", "reported_unit": "TEXT", "normalized_value": "NUMERIC", "normalized_unit": "TEXT",
        "native_currency": "TEXT", "comparison_currency": "TEXT", "fx_rate": "REAL", "fx_date": "DATE", "fx_source": "TEXT",
    },
    "market_data": {"unit": "TEXT"},
}

def connect(path="database/finance_comps.db"):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(path)
    con.row_factory = sqlite3.Row
    return con

def _columns(con, table):
    return {r[1] for r in con.execute(f"PRAGMA table_info({table})").fetchall()}

def init_db(con):
    con.executescript(SCHEMA_PATH.read_text())
    for table, cols in MIGRATIONS.items():
        existing = _columns(con, table)
        for col, decl in cols.items():
            if col not in existing:
                con.execute(f"ALTER TABLE {table} ADD COLUMN {col} {decl}")
def init_db(con):
    con.executescript(SCHEMA_PATH.read_text())
    con.commit()
