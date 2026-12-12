"""DDQ assistant: library, retrieval, similarity threshold, drafting and citation checks."""

import sys
import types

import pytest

from lpintel import db, seed
from lpintel.ddq import (SIMILARITY_THRESHOLD, DDQIndex, check_citations, draft_answer, needs_human)
from lpintel.ddq_library import ANSWERS, DDQ_FUND


@pytest.fixture
def index(tmp_path):
    conn = db.connect(tmp_path / "ddq.db")
    seed.seed(conn)
    return DDQIndex(db.read_ddq(conn))


@pytest.fixture
def no_api(monkeypatch):
    """Make any accidental Anthropic API call fail loudly instead of hitting the network."""
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)

    class Boom:
        def __init__(self, *a, **k):
            raise AssertionError("the Anthropic API must not be called here")
    monkeypatch.setitem(sys.modules, "anthropic", types.SimpleNamespace(Anthropic=Boom))


def test_library_is_seeded_and_marked_fictional(index):
    lib = index.library
    assert 35 <= len(lib) == len(ANSWERS) <= 45
    assert lib["answer_id"].is_unique
    assert (lib["is_fictional"] == 1).all()
    assert set(lib["fund"]) == {DDQ_FUND}
    assert {"Team", "Strategy", "CLO risk management", "Coverage tests", "Valuation",
            "Operations", "Compliance"} <= set(lib["category"])


def test_existing_database_gets_library_backfilled(tmp_path):
    conn = db.connect(tmp_path / "old.db")
    seed.seed(conn)
    conn.execute("DELETE FROM ddq_answers")          # simulate a DB created before this feature
    conn.commit()
    assert db.ddq_is_empty(conn)
    seed.seed_ddq(conn)
    assert len(db.read_ddq(conn)) == len(ANSWERS)


@pytest.mark.parametrize("question, expected", [
    ("How do you track OC test cushions in the CLOs you own?", "DDQ-019"),
    ("Please describe the key man clause.", "DDQ-003"),
    ("What leverage does the fund employ?", "DDQ-010"),
    ("Who is your auditor and administrator?", "DDQ-030"),
    ("How do you value Level 3 assets?", "DDQ-027"),
    ("Describe your cyber security program.", "DDQ-033"),     # spelling variant of "cybersecurity"
    ("Do you hedge FX exposure?", "DDQ-017"),                 # abbreviation expanded to "currency"
    ("How frequently do you report to LPs?", "DDQ-035"),
])
def test_paraphrased_question_retrieves_right_answer(index, question, expected):
    matches = index.retrieve(question)
    assert matches.iloc[0]["answer_id"] == expected
    assert not needs_human(matches)


def test_retrieve_returns_top3_sorted_with_scores(index):
    m = index.retrieve("How do you monitor interest coverage tests?")
    assert len(m) == 3
    assert list(m["score"]) == sorted(m["score"], reverse=True)
    assert m["score"].between(0, 1).all()
    assert index.retrieve("   ").empty


def test_exact_library_question_scores_high(index):
    q = index.library.iloc[0]["question"]
    m = index.retrieve(q)
    assert m.iloc[0]["answer_id"] == index.library.iloc[0]["answer_id"]
    assert m.iloc[0]["score"] > 0.5


@pytest.mark.parametrize("question", [
    "What is your favorite restaurant in London?",
    "How many offices do you have in Asia?",
    "What is your policy on employee parental leave?",
    "Describe the management fee and fee offsets.",
])
def test_off_topic_question_needs_human_and_skips_the_api(index, no_api, question):
    matches = index.retrieve(question)
    assert matches.iloc[0]["score"] < SIMILARITY_THRESHOLD
    result = draft_answer(question, matches, api_key="sk-fake-key")   # key set, but must not be used
    assert result.status == "needs_human"
    assert "needs a human answer" in result.text
    assert result.cited == []


def test_threshold_is_the_boundary(index, no_api):
    matches = index.retrieve("How do you prevent wire fraud?")
    best = float(matches.iloc[0]["score"])
    assert draft_answer("q", matches, threshold=best).status == "drafted"
    assert draft_answer("q", matches, threshold=best + 0.001).status == "needs_human"


def test_template_draft_cites_top_match(index, no_api):
    q = "Who is your fund administrator and auditor?"
    matches = index.retrieve(q)
    result = draft_answer(q, matches)
    assert result.status == "drafted"
    assert result.source.startswith("template")
    assert result.cited == [matches.iloc[0]["answer_id"]]
    assert f"[{matches.iloc[0]['answer_id']}]" in result.text


def test_citation_check_rejects_missing_or_unretrieved_ids():
    assert check_citations("We do X [DDQ-001]. And Y [DDQ-002].", ["DDQ-001", "DDQ-002"]) == ["DDQ-001", "DDQ-002"]
    with pytest.raises(ValueError, match="does not cite"):
        check_citations("We do X.", ["DDQ-001"])
    with pytest.raises(ValueError, match="not retrieved"):
        check_citations("We do X [DDQ-001] and Y [DDQ-099].", ["DDQ-001"])


def _fake_model(monkeypatch, reply: str):
    """Stand-in for the Anthropic client that always returns `reply`."""
    class FakeClient:
        def __init__(self, *a, **k):
            self.messages = self

        def create(self, **kwargs):
            block = types.SimpleNamespace(type="text", text=reply)
            return types.SimpleNamespace(content=[block], stop_reason="end_turn",
                                         usage=types.SimpleNamespace(input_tokens=1, output_tokens=1))
    monkeypatch.setitem(sys.modules, "anthropic", types.SimpleNamespace(Anthropic=FakeClient))


def test_ai_draft_with_valid_citation_is_used(index, monkeypatch):
    _fake_model(monkeypatch, "The administrator is Calder Fund Services [DDQ-030].")
    q = "Who is your fund administrator and auditor?"
    result = draft_answer(q, index.retrieve(q), api_key="sk-fake-key")
    assert result.status == "drafted" and result.cited == ["DDQ-030"]
    assert not result.source.startswith("template")


@pytest.mark.parametrize("reply", ["NO_RELEVANT_ANSWER", "We do not have information on this."])
def test_ai_finding_no_relevant_answer_needs_human(index, monkeypatch, reply):
    """Keyword overlap can pass the threshold; if the model finds nothing relevant, a human answers."""
    _fake_model(monkeypatch, reply)
    q = "What is the fund's carbon footprint from business travel?"
    matches = index.retrieve(q)
    assert not needs_human(matches)          # passes the TF-IDF gate on shared words...
    result = draft_answer(q, matches, api_key="sk-fake-key")
    assert result.status == "needs_human"    # ...but is not pasted in as an irrelevant draft
    assert result.cited == []


def test_ai_draft_with_bad_citation_falls_back_to_template(index, monkeypatch):
    """If the model cites an answer it was not given, the draft is rejected for the template."""
    _fake_model(monkeypatch, "We use Calder Fund Services [DDQ-099].")
    q = "Who is your fund administrator and auditor?"
    result = draft_answer(q, index.retrieve(q), api_key="sk-fake-key")
    assert result.status == "drafted"
    assert "AI draft rejected" in result.source and "DDQ-099" in result.source
    assert "DDQ-099" not in result.cited
