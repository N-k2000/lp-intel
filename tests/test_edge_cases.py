"""Edge cases: unusual input, failure paths and boundaries across the DDQ assistant, briefs and pages.

None of these call the real Anthropic API: the AI path uses a fake client and API keys are blanked.
"""

import re
import sys
import types
import warnings
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

from lpintel import OUR_FIRM, db, seed
from lpintel.analytics import changed_rows
from lpintel.briefs import build_context, generate_brief, verify_brief
from lpintel.ddq import NO_MATCH, RESULT_COLUMNS, DDQIndex, draft_answer, is_stale, stale_citations

ROOT = Path(__file__).resolve().parent.parent
FEES = "What are the management fee and carried interest terms?"
LIFE_SCIENCES = 4          # its terms answer DDQ-509 was last reviewed ~650 days ago


@pytest.fixture
def conn(tmp_path):
    c = db.connect(tmp_path / "edge.db")
    seed.seed(c)
    return c


@pytest.fixture
def index(conn):
    return DDQIndex(db.read_ddq(conn))


def _fake_model(monkeypatch, reply="", stop_reason="end_turn", error=None):
    """Stand-in for the Anthropic client: returns `reply`, or raises `error`."""
    class FakeClient:
        def __init__(self, *a, **k):
            self.messages = self

        def create(self, **kwargs):
            if error:
                raise error
            block = types.SimpleNamespace(type="text", text=reply)
            return types.SimpleNamespace(content=[block], stop_reason=stop_reason,
                                         usage=types.SimpleNamespace(input_tokens=1, output_tokens=1))
    monkeypatch.setitem(sys.modules, "anthropic", types.SimpleNamespace(Anthropic=FakeClient))


# ---------- DDQ retrieval: unusual questions ----------

@pytest.mark.parametrize("question", ["", "   \n\t"])
def test_blank_question_returns_no_matches(index, question):
    assert index.retrieve(question, 1).empty


@pytest.mark.parametrize("question", ["the and of it is", "???!!!"])
def test_contentless_question_needs_human(index, question):
    assert draft_answer(question, index.retrieve(question, 1)).status == "needs_human"


@pytest.mark.parametrize("question", ["Décrivez votre programme de cybersécurité 🔐",
                                      "cybersecurity program " * 2500])        # ~50k characters
def test_unicode_and_very_long_questions_do_not_crash(index, question):
    assert len(index.retrieve(question, 1)) == 3


def test_sql_injection_text_is_just_text(index, conn):
    before = len(db.read_ddq(conn))
    assert len(index.retrieve("'; DROP TABLE ddq_answers; --", 1)) == 3
    assert len(db.read_ddq(conn)) == before


def test_matching_ignores_case(index):
    upper = index.retrieve("DESCRIBE YOUR CYBERSECURITY PROGRAM", 2)["answer_id"].tolist()
    lower = index.retrieve("describe your cybersecurity program", 2)["answer_id"].tolist()
    assert upper == lower


@pytest.mark.parametrize("fund_id", ["3", np.int64(3), 3.0])
def test_fund_id_types_stay_scoped(index, fund_id):
    assert set(index.retrieve("management fee", fund_id, k=10)["scope"]) <= {"Firm", "3"}


def test_unknown_fund_gets_only_firm_answers(index):
    assert set(index.retrieve("management fee", 999, k=10)["scope"]) == {"Firm"}


def test_k_bounds(index):
    assert index.retrieve("fees", 1, k=0).empty
    assert len(index.retrieve("fees", 1, k=500)) == int(index.in_scope(1).sum())


def test_scores_are_between_0_and_1_and_sorted(index):
    scores = index.retrieve("valuation of level 3 assets", 5, k=20)["score"]
    assert scores.between(0, 1).all() and scores.is_monotonic_decreasing


# ---------- DDQ: empty library ----------

def test_empty_library_does_not_crash(conn):
    empty = DDQIndex(db.read_ddq(conn).iloc[:0])
    assert empty.is_empty
    matches = empty.retrieve("Describe your cybersecurity program.", 1)
    assert matches.empty and list(matches.columns) == RESULT_COLUMNS
    assert draft_answer("Describe your cybersecurity program.", matches).status == "needs_human"


def test_ddq_page_explains_an_empty_library(temp_db, monkeypatch):
    st.cache_resource.clear()
    real_read = db.read_ddq
    monkeypatch.setattr(db, "read_ddq", lambda c: real_read(c).iloc[:0])
    at = AppTest.from_file(str(ROOT / "pages/5_DDQ_Assistant.py"), default_timeout=30)
    at.secrets["ANTHROPIC_API_KEY"] = ""
    at.run()
    st.cache_resource.clear()      # don't leave the empty index cached for later tests
    assert not at.exception
    assert any("library is empty" in e.value for e in at.error)
    assert not at.button                           # nothing to search, so no draft button


# ---------- DDQ: AI failure paths (fake client) ----------

def test_api_error_falls_back_to_template_and_keeps_stale_warning(index, monkeypatch):
    _fake_model(monkeypatch, error=RuntimeError("network down"))
    result = draft_answer(FEES, index.retrieve(FEES, LIFE_SCIENCES), api_key="sk-fake-key",
                          today=seed.TODAY)
    assert result.status == "drafted" and "AI draft rejected" in result.source
    assert [s["answer_id"] for s in result.stale] == ["DDQ-509"]


def test_truncated_ai_reply_falls_back_to_template(index, monkeypatch):
    _fake_model(monkeypatch, "Fees are standard [DDQ-509", stop_reason="max_tokens")
    result = draft_answer(FEES, index.retrieve(FEES, LIFE_SCIENCES), api_key="sk-fake-key")
    assert "cut off" in result.source


def test_repeated_citations_are_counted_once(index, monkeypatch):
    matches = index.retrieve(FEES, LIFE_SCIENCES)
    top = matches["answer_id"].iloc[0]
    _fake_model(monkeypatch, f"Fees are standard [{top}]. Carry is standard [{top}] [{top}].")
    assert draft_answer(FEES, matches, api_key="sk-fake-key").cited == [top]


@pytest.mark.parametrize("reply", ["", "Fees are standard [ddq-509].",
                                   f"{NO_MATCH} but see [DDQ-509]"])
def test_empty_malformed_or_no_match_reply_needs_human(index, monkeypatch, reply):
    _fake_model(monkeypatch, reply)
    result = draft_answer(FEES, index.retrieve(FEES, LIFE_SCIENCES), api_key="sk-fake-key")
    assert result.status == "needs_human" and result.cited == []


# ---------- Staleness boundaries ----------

@pytest.mark.parametrize("reviewed, today, stale", [
    ("2025-12-12", date(2026, 12, 12), False),     # exactly 12 months
    ("2025-12-11", date(2026, 12, 12), True),      # 12 months and a day
    ("2024-02-29", date(2025, 2, 28), False),      # leap day
    ("2030-01-01", date(2026, 12, 12), False),     # future date
    (None, date(2026, 12, 12), True),
    ("", date(2026, 12, 12), True),
    ("not a date", date(2026, 12, 12), True),
    (float("nan"), date(2026, 12, 12), True),
])
def test_is_stale_edge_dates(reviewed, today, stale):
    assert is_stale(reviewed, today) is stale


def test_stale_citations_ignores_ids_not_retrieved(index):
    assert stale_citations(["DDQ-999"], index.retrieve(FEES, LIFE_SCIENCES), seed.TODAY) == []


# ---------- Library and database integrity ----------

def test_library_integrity(conn):
    lib = db.read_ddq(conn)
    fund_ids = {str(f) for (f,) in conn.execute("SELECT fund_id FROM funds")}
    assert lib["answer_id"].is_unique
    assert lib["answer_id"].str.fullmatch(r"DDQ-\d{3}").all()
    for col in ["question", "answer", "owner"]:
        assert (lib[col].fillna("").str.strip() != "").all(), col
    assert set(lib["scope"]) <= {"Firm"} | fund_ids


def test_migrate_and_ensure_are_idempotent(conn):
    n = len(db.read_ddq(conn))
    assert db.migrate_ddq(conn) is False
    assert seed.ensure_ddq(conn) == 0
    assert len(db.read_ddq(conn)) == n


def test_ensure_restores_a_deleted_answer(conn):
    conn.execute("DELETE FROM ddq_answers WHERE answer_id = 'DDQ-101'")
    conn.commit()
    assert seed.ensure_ddq(conn) == 1


# ---------- Briefs: every LP and fund ----------

def test_template_brief_is_clean_and_verified_for_every_lp_and_fund(tables):
    open_funds = tables["funds"].loc[tables["funds"]["status"] != "Closed", "fund_id"].astype(int)
    assert 5 not in set(open_funds)        # the closed structured credit fund is not offered
    for lp_id in tables["lps"]["lp_id"].astype(int):
        for fund_id in open_funds:
            context = build_context(tables, lp_id, fund_id, OUR_FIRM)
            text, _ = generate_brief(context, api_key=None)
            assert not re.search(r"\bnan\b|\$None|: None\b", text, re.I), (lp_id, fund_id)
            assert verify_brief(text, context)["unverified"] == [], (lp_id, fund_id)


# ---------- Pipeline change detection ----------

def test_changed_rows_treats_blanks_as_equal_and_does_not_warn():
    original = pd.DataFrame({"stage": ["Pitch", "DD"], "expected_musd": [50.0, np.nan],
                             "next_step": [None, "Call"]}, index=[1, 2])
    edited = original.copy()
    edited.loc[2, "expected_musd"] = np.nan          # still blank: not a change
    with warnings.catch_warnings():
        warnings.simplefilter("error")               # any pandas deprecation warning fails the test
        assert not changed_rows(original, edited).any()
        edited.loc[1, "next_step"] = "Send deck"
        edited.loc[2, "expected_musd"] = 75.0
        assert changed_rows(original, edited).tolist() == [True, True]


# ---------- Pages ----------

def _page(name):
    at = AppTest.from_file(str(ROOT / "pages" / name), default_timeout=60)
    at.secrets["ANTHROPIC_API_KEY"] = ""
    return at.run()


def test_ddq_button_is_disabled_for_blank_questions(temp_db):
    at = _page("5_DDQ_Assistant.py")
    assert at.button[0].disabled
    at.text_area[0].input("   ").run()
    assert at.button[0].disabled


def test_ddq_page_handles_odd_questions_for_every_fund(temp_db):
    at = _page("5_DDQ_Assistant.py")
    for i in range(len(at.selectbox[0].options)):
        for question in ["Describe your cybersecurity program.", "🔐💥", "x" * 5000]:
            at.selectbox[0].select_index(i).run()
            at.text_area[0].input(question).run()
            at.button[0].click().run()
            assert not at.exception, (i, question[:20], at.exception)


def test_ddq_switching_fund_clears_the_draft(temp_db):
    at = _page("5_DDQ_Assistant.py")
    at.selectbox[0].select(LIFE_SCIENCES).run()
    at.text_area[0].input(FEES).run()
    at.button[0].click().run()
    assert any("Draft answer" in s.value for s in at.subheader)
    at.selectbox[0].select(1).run()
    assert not any("Draft answer" in s.value for s in at.subheader)


def test_ddq_library_stale_filter(temp_db):
    at = _page("5_DDQ_Assistant.py")
    at.checkbox[0].check().run()
    view = at.dataframe[0].value
    assert len(view) > 0 and view["stale"].all()


def test_meeting_prep_brief_for_every_lp(temp_db):
    at = _page("3_Meeting_Prep.py")
    assert not any("Structured Credit" in f for f in at.selectbox[1].options)
    for lp in at.selectbox[0].options:
        at.selectbox[0].select(lp).run()
        at.button[0].click().run()
        assert not at.exception and not at.error, lp
        assert any("All figures verified" in s.value for s in at.success), lp


def test_pipeline_page_renders_without_pandas_warnings(temp_db):
    with warnings.catch_warnings():
        warnings.simplefilter("error", FutureWarning)
        warnings.filterwarnings("error", message=".*fill value.*")
        at = _page("2_Pipeline.py")
    assert not at.exception, at.exception
