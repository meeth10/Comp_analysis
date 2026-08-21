import sqlite3
from pathlib import Path

SCHEMA_PATH = Path(__file__).resolve().parents[3] / "database" / "schema.sql"

def connect(path="database/finance_comps.db"):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(path)
    con.row_factory = sqlite3.Row
    return con

def init_db(con):
    con.executescript(SCHEMA_PATH.read_text())
    con.commit()
