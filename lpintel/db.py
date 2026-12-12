"""Database layer: one SQLite file, a small schema, and helpers to read tables as DataFrames."""

import os
import sqlite3
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DB = ROOT / "data" / "lpintel.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS lps (
    lp_id           INTEGER PRIMARY KEY,
    name            TEXT NOT NULL UNIQUE,
    lp_type         TEXT NOT NULL,      -- Public Pension, Endowment, Foundation, Sovereign Wealth, Insurance, Family Office, Fund of Funds
    region          TEXT,
    hq_city         TEXT,
    aum_musd        REAL,               -- total assets, $ millions
    pe_target_pct   REAL,               -- policy target allocation to private equity, % of AUM
    pe_actual_pct   REAL,               -- current allocation to private equity, % of AUM
    consultant      TEXT,
    last_updated    TEXT                -- ISO date the record was last refreshed
);

CREATE TABLE IF NOT EXISTS contacts (
    contact_id      INTEGER PRIMARY KEY,
    lp_id           INTEGER NOT NULL REFERENCES lps(lp_id),
    name            TEXT NOT NULL,
    title           TEXT,
    email           TEXT,
    phone           TEXT,
    last_verified   TEXT
);

CREATE TABLE IF NOT EXISTS funds (
    fund_id         INTEGER PRIMARY KEY,
    name            TEXT NOT NULL UNIQUE,
    strategy        TEXT NOT NULL,
    vintage         INTEGER,
    target_musd     REAL,
    status          TEXT                -- Pre-marketing, Fundraising, Closed
);

-- Historical commitments an LP has made to ANY manager (the kind of data Preqin / public pension reports provide)
CREATE TABLE IF NOT EXISTS commitments (
    commitment_id   INTEGER PRIMARY KEY,
    lp_id           INTEGER NOT NULL REFERENCES lps(lp_id),
    manager         TEXT NOT NULL,
    fund_name       TEXT NOT NULL,
    strategy        TEXT NOT NULL,
    vintage         INTEGER,
    amount_musd     REAL
);

-- Our firm's fundraising pipeline: one row per LP per fund being raised
CREATE TABLE IF NOT EXISTS pipeline (
    pipeline_id     INTEGER PRIMARY KEY,
    lp_id           INTEGER NOT NULL REFERENCES lps(lp_id),
    fund_id         INTEGER NOT NULL REFERENCES funds(fund_id),
    stage           TEXT NOT NULL,
    expected_musd   REAL,
    probability     REAL,               -- 0.0 - 1.0
    owner           TEXT,               -- coverage officer
    next_step       TEXT,
    updated         TEXT,
    UNIQUE (lp_id, fund_id)
);

CREATE TABLE IF NOT EXISTS meetings (
    meeting_id      INTEGER PRIMARY KEY,
    lp_id           INTEGER NOT NULL REFERENCES lps(lp_id),
    date            TEXT NOT NULL,
    attendees       TEXT,
    notes           TEXT
);

-- Approved DDQ answers for the FICTIONAL "Northbridge Structured Credit Fund" (synthetic demo content)
CREATE TABLE IF NOT EXISTS ddq_answers (
    answer_id       TEXT PRIMARY KEY,   -- e.g. DDQ-007, cited in drafted answers
    fund            TEXT NOT NULL,
    category        TEXT NOT NULL,
    question        TEXT NOT NULL,
    answer          TEXT NOT NULL,
    approved_by     TEXT,
    approved_on     TEXT,
    is_fictional    INTEGER NOT NULL DEFAULT 1
);
"""

TABLES = ["lps", "contacts", "funds", "commitments", "pipeline", "meetings"]


def db_path() -> Path:
    return Path(os.environ.get("LPINTEL_DB", DEFAULT_DB))


def connect(path: Path | str | None = None) -> sqlite3.Connection:
    path = Path(path) if path else db_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path, check_same_thread=False)
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript(SCHEMA)
    return conn


def is_empty(conn: sqlite3.Connection) -> bool:
    return conn.execute("SELECT COUNT(*) FROM lps").fetchone()[0] == 0


def read_table(conn: sqlite3.Connection, table: str) -> pd.DataFrame:
    if table not in TABLES:
        raise ValueError(f"Unknown table: {table}")
    return pd.read_sql_query(f"SELECT * FROM {table}", conn)


def load_all(conn: sqlite3.Connection) -> dict[str, pd.DataFrame]:
    return {t: read_table(conn, t) for t in TABLES}


def read_ddq(conn: sqlite3.Connection) -> pd.DataFrame:
    """The DDQ answer library. Kept out of TABLES because it is not CRM data."""
    return pd.read_sql_query("SELECT * FROM ddq_answers ORDER BY answer_id", conn)


def ddq_is_empty(conn: sqlite3.Connection) -> bool:
    return conn.execute("SELECT COUNT(*) FROM ddq_answers").fetchone()[0] == 0


def update_pipeline_row(conn, pipeline_id: int, stage: str, expected_musd: float,
                        probability: float, next_step: str, updated: str) -> None:
    conn.execute(
        """UPDATE pipeline
           SET stage = ?, expected_musd = ?, probability = ?, next_step = ?, updated = ?
           WHERE pipeline_id = ?""",
        (stage, expected_musd, probability, next_step, updated, pipeline_id),
    )
    conn.commit()


def add_meeting(conn, lp_id: int, date: str, attendees: str, notes: str) -> None:
    conn.execute(
        "INSERT INTO meetings (lp_id, date, attendees, notes) VALUES (?, ?, ?, ?)",
        (lp_id, date, attendees, notes),
    )
    conn.commit()
