"""Database layer: one SQLite file, a small schema, and helpers to read tables as DataFrames."""

import os
import sqlite3
from pathlib import Path

import pandas as pd

from .ddq_library import FIRM, SC_FUND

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

-- Approved DDQ answers for the FICTIONAL firm (synthetic demo content).
-- scope is 'Firm' (applies to every fund) or a fund_id from funds, stored as text (e.g. '5').
CREATE TABLE IF NOT EXISTS ddq_answers (
    answer_id       TEXT PRIMARY KEY,   -- e.g. DDQ-007, cited in drafted answers
    scope           TEXT NOT NULL,
    category        TEXT NOT NULL,
    question        TEXT NOT NULL,
    answer          TEXT NOT NULL,
    owner           TEXT,
    last_reviewed   TEXT                -- ISO date the answer was last reviewed/approved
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
    migrate_ddq(conn)
    return conn


def ensure_fund(conn: sqlite3.Connection, fund: dict) -> int:
    """Return the fund_id for fund["name"], inserting the fund if it is missing."""
    row = conn.execute("SELECT fund_id FROM funds WHERE name = ?", (fund["name"],)).fetchone()
    if row:
        return row[0]
    cur = conn.execute(
        "INSERT INTO funds (name, strategy, vintage, target_musd, status) VALUES (?,?,?,?,?)",
        (fund["name"], fund["strategy"], fund["vintage"], fund["target_musd"], fund["status"]))
    conn.commit()
    return cur.lastrowid


def migrate_ddq(conn: sqlite3.Connection) -> bool:
    """Upgrade a v1 (single-fund) ddq_answers table to the scoped schema, keeping every row.

    v1 columns: answer_id, fund, category, question, answer, approved_by, approved_on, is_fictional.
    Every v1 answer described the structured credit fund, so it is scoped to that fund's id
    (the fund is added to the funds table if needed). approved_by -> owner, approved_on -> last_reviewed.
    Returns True if a migration ran. Safe to call on every connect.
    """
    cols = {r[1] for r in conn.execute("PRAGMA table_info(ddq_answers)")}
    if "scope" in cols:
        return False
    sc_fund_id = ensure_fund(conn, SC_FUND)
    conn.executescript("""
        ALTER TABLE ddq_answers RENAME TO ddq_answers_v1;
        CREATE TABLE ddq_answers (
            answer_id TEXT PRIMARY KEY, scope TEXT NOT NULL, category TEXT NOT NULL,
            question TEXT NOT NULL, answer TEXT NOT NULL, owner TEXT, last_reviewed TEXT);
    """)
    conn.execute(
        """INSERT INTO ddq_answers (answer_id, scope, category, question, answer, owner, last_reviewed)
           SELECT answer_id, ?, category, question, answer, approved_by, approved_on FROM ddq_answers_v1""",
        (str(sc_fund_id),))
    conn.execute("DROP TABLE ddq_answers_v1")
    conn.commit()
    return True


def is_empty(conn: sqlite3.Connection) -> bool:
    return conn.execute("SELECT COUNT(*) FROM lps").fetchone()[0] == 0


def read_table(conn: sqlite3.Connection, table: str) -> pd.DataFrame:
    if table not in TABLES:
        raise ValueError(f"Unknown table: {table}")
    return pd.read_sql_query(f"SELECT * FROM {table}", conn)


def load_all(conn: sqlite3.Connection) -> dict[str, pd.DataFrame]:
    return {t: read_table(conn, t) for t in TABLES}


def read_ddq(conn: sqlite3.Connection) -> pd.DataFrame:
    """The DDQ answer library with a readable scope_name. Kept out of TABLES (it is not CRM data)."""
    return pd.read_sql_query(
        """SELECT a.*, CASE WHEN a.scope = ? THEN ? ELSE f.name END AS scope_name
           FROM ddq_answers a LEFT JOIN funds f ON a.scope = CAST(f.fund_id AS TEXT)
           ORDER BY a.answer_id""", conn, params=(FIRM, FIRM))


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
