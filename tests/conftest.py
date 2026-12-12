import os
import sys
import types
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from lpintel import db, seed  # noqa: E402


class _BlockedAnthropic:
    def __init__(self, *a, **k):
        raise AssertionError("tests must never call the real Anthropic API; use a fake client")


@pytest.fixture(autouse=True)
def _never_call_the_real_api(monkeypatch):
    """Guard every test against real API calls.

    Streamlit copies root-level secrets from .streamlit/secrets.toml into os.environ when a page
    reads st.secrets, so a page test without blanked secrets can leave the real key in the
    environment for every later test. Clear it before and after each test (directly, not via
    monkeypatch, which would restore a leaked key), and replace the anthropic module so any call
    fails loudly. Tests that need the AI path install their own fake client on top of this.
    """
    os.environ.pop("ANTHROPIC_API_KEY", None)
    monkeypatch.setitem(sys.modules, "anthropic", types.SimpleNamespace(Anthropic=_BlockedAnthropic))
    yield
    os.environ.pop("ANTHROPIC_API_KEY", None)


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
