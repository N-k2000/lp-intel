"""Smoke tests: every page renders without raising, using Streamlit's built-in test runner."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parent.parent
PAGES = ["Dashboard.py", "pages/1_LP_Explorer.py", "pages/2_Pipeline.py",
         "pages/3_Meeting_Prep.py", "pages/4_Data_Quality.py"]


@pytest.mark.parametrize("page", PAGES)
def test_page_renders(page, temp_db):
    at = AppTest.from_file(str(ROOT / page), default_timeout=30).run()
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
