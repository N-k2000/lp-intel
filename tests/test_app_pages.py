"""Smoke tests: every page renders without raising, using Streamlit's built-in test runner."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parent.parent
PAGES = ["Dashboard.py", "pages/1_LP_Explorer.py", "pages/2_Pipeline.py",
         "pages/3_Meeting_Prep.py", "pages/4_Data_Quality.py", "pages/5_DDQ_Assistant.py"]


@pytest.mark.parametrize("page", PAGES)
def test_page_renders(page, temp_db):
    at = AppTest.from_file(str(ROOT / page), default_timeout=30)
    at.secrets["ANTHROPIC_API_KEY"] = ""   # don't read the real secrets file (see conftest)
    at.run()
    assert not at.exception, at.exception


def test_meeting_prep_generates_brief(temp_db, monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    at = AppTest.from_file(str(ROOT / "pages/3_Meeting_Prep.py"), default_timeout=30)
    at.secrets["ANTHROPIC_API_KEY"] = ""   # never call the real API from tests
    at.run()
    at.button[0].click().run()
    assert not at.exception
    assert any("Snapshot" in m.value for m in at.markdown)
    assert any("All figures verified" in s.value for s in at.success)


def _ddq_page(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    at = AppTest.from_file(str(ROOT / "pages/5_DDQ_Assistant.py"), default_timeout=30)
    at.secrets["ANTHROPIC_API_KEY"] = ""   # never call the real API from tests
    return at.run()


def _ask(at, fund_id: int, question: str):
    at.selectbox[0].select(fund_id).run()          # first selectbox is the fund selector
    at.text_area[0].input(question).run()
    at.button[0].click().run()
    assert not at.exception, at.exception
    return at


def test_ddq_assistant_drafts_flags_and_scopes(temp_db, monkeypatch):
    at = _ddq_page(monkeypatch)
    _ask(at, 5, "Who is your auditor and administrator?")
    assert any("[DDQ-030]" in m.value for m in at.markdown)
    labels = [e.label for e in at.expander]
    assert any("Northbridge Structured Credit Fund I" in l or "· Firm ·" in l for l in labels)
    assert not any("Buyout" in l for l in labels)          # another fund's answers never shown
    _ask(at, 1, "Which sports teams do you sponsor?")
    assert any("Needs human answer" in e.value for e in at.error)


def test_ddq_assistant_warns_on_stale_citation(temp_db, monkeypatch):
    at = _ddq_page(monkeypatch)
    _ask(at, 4, "What are the management fee and carried interest terms?")   # cites DDQ-509, ~650 days old
    assert any("Review before sending" in w.value and "DDQ-509" in w.value for w in at.warning)
    _ask(at, 1, "What are the management fee and carried interest terms?")   # DDQ-209, reviewed recently
    assert not any("Review before sending" in w.value for w in at.warning)
