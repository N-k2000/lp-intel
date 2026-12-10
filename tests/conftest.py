import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from lpintel import db, seed  # noqa: E402


@pytest.fixture
def tables(tmp_path):
    conn = db.connect(tmp_path / "test.db")
    seed.seed(conn)
    return db.load_all(conn)


@pytest.fixture
def temp_db(tmp_path, monkeypatch):
    """Point the Streamlit app at a throwaway database."""
    monkeypatch.setenv("LPINTEL_DB", str(tmp_path / "app.db"))
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    return tmp_path / "app.db"
