"""DDQ assistant: firm-wide library, migration, scoped retrieval, threshold, staleness, drafting."""

import sys
import types
from datetime import date

import pytest

from lpintel import db, seed
from lpintel.ddq import (SIMILARITY_THRESHOLD, DDQIndex, check_citations, draft_answer, is_stale,
                         needs_human)
from lpintel.ddq_library import FIRM, FIRM_ANSWERS, FUND_ANSWERS, SC_ANSWERS, SC_FUND, library_rows

TODAY = seed.TODAY            # the date the synthetic review dates are relative to
SC_ID = 5                     # Northbridge Structured Credit Fund I, appended as fund 5


@pytest.fixture
def conn(tmp_path):
    c = db.connect(tmp_path / "ddq.db")
    seed.seed(c)
    return c


@pytest.fixture
def index(conn):
    return DDQIndex(db.read_ddq(conn))


@pytest.fixture
def fund_ids(conn):
    return [r[0] for r in conn.execute("SELECT fund_id FROM funds ORDER BY fund_id")]


@pytest.fixture
def no_api(monkeypatch):
    """Make any accidental Anthropic API call fail loudly instead of hitting the network."""
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)

    class Boom:
        def __init__(self, *a, **k):
            raise AssertionError("the Anthropic API must not be called here")
    monkeypatch.setitem(sys.modules, "anthropic", types.SimpleNamespace(Anthropic=Boom))


# ---------------- data model ----------------

def test_schema_has_the_scoped_columns(conn):
    cols = [r[1] for r in conn.execute("PRAGMA table_info(ddq_answers)")]
    assert cols == ["answer_id", "scope", "category", "question", "answer", "owner", "last_reviewed"]


def test_library_covers_firm_and_every_fund(index, fund_ids, conn):
    lib = index.library
    assert len(lib) == len(library_rows()) == len(SC_ANSWERS) + len(FIRM_ANSWERS) + 40
    assert lib["answer_id"].is_unique
    assert set(lib["scope"]) == {FIRM} | {str(f) for f in fund_ids}     # every scope is Firm or a real fund
    assert 18 <= (lib["scope"] == FIRM).sum() <= 22
    for f in fund_ids:
        assert (lib["scope"] == str(f)).sum() >= 10
    assert lib["owner"].notna().all() and lib["last_reviewed"].notna().all()
    assert lib["scope_name"].notna().all()
    assert len(FUND_ANSWERS) == 4


def test_structured_credit_answers_kept_and_scoped_to_new_fund(index, conn):
    name, strategy, status = conn.execute(
        "SELECT name, strategy, status FROM funds WHERE fund_id = ?", (SC_ID,)).fetchone()
    assert (name, strategy, status) == (SC_FUND["name"], "Structured Credit", "Closed")
    sc = index.library[index.library["scope"] == str(SC_ID)]
    assert list(sc["answer_id"]) == [f"DDQ-{i:03d}" for i in range(1, 43)]
    assert list(sc["question"]) == [q for _, q, _ in SC_ANSWERS]
    assert list(sc["answer"]) == [a for _, _, a in SC_ANSWERS]


def test_some_answers_are_stale(index):
    stale = index.library[index.library["last_reviewed"].map(lambda d: is_stale(d, TODAY))]
    assert 3 <= len(stale) <= 10
    assert {"DDQ-113", "DDQ-509"} <= set(stale["answer_id"])


def _make_v1_database(path):
    """A database as the single-fund version of the app left it: v1 table, no fund 5."""
    c = db.connect(path)
    seed.seed(c)
    c.executescript("""
        DROP TABLE ddq_answers;
        DELETE FROM funds WHERE fund_id = 5;
        CREATE TABLE ddq_answers (answer_id TEXT PRIMARY KEY, fund TEXT NOT NULL, category TEXT NOT NULL,
            question TEXT NOT NULL, answer TEXT NOT NULL, approved_by TEXT, approved_on TEXT,
            is_fictional INTEGER NOT NULL DEFAULT 1);
        INSERT INTO ddq_answers VALUES
            ('DDQ-001', 'Northbridge Structured Credit Fund', 'Team', 'Old Q1', 'Edited answer 1', 'IR & Legal', '2026-03-01', 1),
            ('DDQ-002', 'Northbridge Structured Credit Fund', 'Team', 'Old Q2', 'Edited answer 2', 'IR & Legal', '2025-01-15', 1);
    """)
    c.commit()
    c.close()


def test_v1_table_is_migrated_keeping_every_row(tmp_path):
    path = tmp_path / "v1.db"
    _make_v1_database(path)
    c = db.connect(path)                                   # migration runs on connect
    cols = [r[1] for r in c.execute("PRAGMA table_info(ddq_answers)")]
    assert cols == ["answer_id", "scope", "category", "question", "answer", "owner", "last_reviewed"]
    sc_id = c.execute("SELECT fund_id FROM funds WHERE name = ?", (SC_FUND["name"],)).fetchone()[0]
    rows = c.execute("SELECT answer_id, scope, answer, owner, last_reviewed FROM ddq_answers "
                     "ORDER BY answer_id").fetchall()
    assert rows == [("DDQ-001", str(sc_id), "Edited answer 1", "IR & Legal", "2026-03-01"),
                    ("DDQ-002", str(sc_id), "Edited answer 2", "IR & Legal", "2025-01-15")]
    assert not db.migrate_ddq(c)                           # idempotent: second run does nothing


def test_upgrade_adds_missing_answers_without_overwriting(tmp_path):
    path = tmp_path / "v1.db"
    _make_v1_database(path)
    c = db.connect(path)
    added = seed.ensure_ddq(c)
    assert added == len(library_rows()) - 2
    assert c.execute("SELECT answer FROM ddq_answers WHERE answer_id = 'DDQ-001'").fetchone()[0] == "Edited answer 1"
    assert seed.ensure_ddq(c) == 0


# ---------------- scoped retrieval ----------------

def test_retrieve_requires_a_fund(index):
    with pytest.raises(TypeError):
        index.retrieve("What is the fund's investment strategy?")


def test_retrieval_never_returns_another_funds_answers(index, fund_ids):
    """(a) Ask EVERY library question (including other funds' exact wording) for EVERY fund."""
    questions = index.library["question"].tolist()
    for f in fund_ids:
        allowed = {FIRM, str(f)}
        for q in questions:
            got = set(index.retrieve(q, f, k=5)["scope"])
            assert got <= allowed, (f, q, got)


def test_same_question_returns_the_selected_funds_own_answer(index, fund_ids):
    q = "What are the management fee and carried interest terms?"
    owners = {}
    for f in fund_ids:
        top = index.retrieve(q, f).iloc[0]
        if f != SC_ID:                                      # funds 1-4 each have their own terms answer
            assert top["scope"] == str(f)
            owners[f] = top["answer_id"]
    assert len(set(owners.values())) == 4                   # four different answers, one per fund


def test_firm_level_answers_are_returned_for_every_fund(index, fund_ids):
    """(b) Firm-wide questions find the firm answer whichever fund is selected."""
    for f in fund_ids:
        assert index.in_scope(f)[index.library["scope"] == FIRM].all()
        for q, expected in [("Who owns the management company?", "DDQ-104"),
                            ("What is your AUM?", "DDQ-102"),
                            ("Describe your AML and KYC checks.", "DDQ-107")]:
            top = index.retrieve(q, f).iloc[0]
            assert (top["answer_id"], top["scope"], top["scope_name"]) == (expected, FIRM, FIRM), (f, q)


@pytest.mark.parametrize("fund_id, question, expected", [
    (SC_ID, "How do you track OC test cushions in the CLOs you own?", "DDQ-019"),
    (SC_ID, "Please describe the key man clause.", "DDQ-003"),
    (SC_ID, "What leverage does the fund employ?", "DDQ-010"),
    (SC_ID, "Who is your auditor and administrator?", "DDQ-030"),
    (SC_ID, "How do you value Level 3 assets?", "DDQ-027"),
    (SC_ID, "Do you hedge FX exposure?", "DDQ-017"),           # abbreviation expanded to "currency"
    (1, "Describe your cyber security program.", "DDQ-109"),   # spelling variant of "cybersecurity"
    (1, "What are the fees and carry?", "DDQ-209"),
    (2, "What is the default and recovery experience?", "DDQ-306"),
    (3, "Describe the key man clause.", "DDQ-404"),
    (4, "What is the track record of prior funds?", "DDQ-505"),
    (2, "When was the BCP last tested?", "DDQ-113"),
])
def test_paraphrased_question_retrieves_right_answer(index, fund_id, question, expected):
    matches = index.retrieve(question, fund_id)
    assert matches.iloc[0]["answer_id"] == expected
    assert not needs_human(matches)


def test_retrieve_returns_top3_with_display_fields(index):
    m = index.retrieve("How do you monitor interest coverage tests?", SC_ID)
    assert len(m) == 3
    assert list(m["score"]) == sorted(m["score"], reverse=True)
    assert m["score"].between(0, 1).all()
    assert {"score", "scope", "scope_name", "owner", "last_reviewed"} <= set(m.columns)
    assert index.retrieve("   ", SC_ID).empty


def test_every_library_question_finds_itself_in_scope(index, fund_ids):
    """Each approved question, asked for a fund where it is in scope, comes back first and well
    above the threshold. (Questions shared word-for-word across funds score lower than unique ones,
    because TF-IDF down-weights common wording, so the bar is 0.3 rather than a near-1 score.)"""
    for r in index.library.itertuples():
        for f in (fund_ids if r.scope == FIRM else [int(r.scope)]):
            top = index.retrieve(r.question, f).iloc[0]
            # top-1 is this answer, or an in-scope answer to the identical question
            # (e.g. firm DDQ-119 and Structured Credit DDQ-032 share a wire-controls question)
            assert top["question"] == r.question, (r.answer_id, f, top["answer_id"])
            assert top["score"] >= 0.3, (r.answer_id, f, top["score"])


# ---------------- threshold ("Needs human answer") ----------------

@pytest.mark.parametrize("fund_id, question", [
    (SC_ID, "What is your policy on employee parental leave?"),
    (SC_ID, "Describe the management fee and fee offsets."),   # fund 5 has no fee answer (funds 1-4 do)
    (1, "Describe your venture capital deal sourcing in biotech."),
    (1, "Which sports teams do you sponsor?"),
])
def test_off_topic_question_needs_human_and_skips_the_api(index, no_api, fund_id, question):
    matches = index.retrieve(question, fund_id)
    assert matches.iloc[0]["score"] < SIMILARITY_THRESHOLD
    result = draft_answer(question, matches, api_key="sk-fake-key")   # key set, but must not be used
    assert result.status == "needs_human"
    assert "needs a human answer" in result.text
    assert result.cited == [] and result.stale == []


def test_threshold_is_the_boundary(index, no_api):
    matches = index.retrieve("How do you prevent wire fraud?", SC_ID)
    best = float(matches.iloc[0]["score"])
    assert draft_answer("q", matches, threshold=best).status == "drafted"
    assert draft_answer("q", matches, threshold=best + 0.001).status == "needs_human"


# ---------------- staleness ("Review before sending") ----------------

def test_is_stale_boundary():
    today = date(2026, 12, 10)
    assert not is_stale("2025-12-10", today)    # exactly 12 months: still fresh
    assert is_stale("2025-12-09", today)        # one day older: stale
    assert not is_stale("2026-11-01", today)
    assert is_stale(None, today) and is_stale("not a date", today)   # unknown review date is flagged


def test_stale_warning_fires_when_a_cited_answer_is_old(index, no_api):
    """(c) Fund 4's terms answers were last reviewed ~650 days ago."""
    q = "What are the management fee and carried interest terms?"
    matches = index.retrieve(q, 4)
    assert matches.iloc[0]["answer_id"] == "DDQ-509"
    result = draft_answer(q, matches, today=TODAY)
    assert result.status == "drafted" and result.cited == ["DDQ-509"]
    assert [s["answer_id"] for s in result.stale] == ["DDQ-509"]
    assert result.stale[0]["last_reviewed"] == matches.iloc[0]["last_reviewed"]
    assert result.stale[0]["owner"] == "IR team"


def test_no_stale_warning_for_recently_reviewed_answers(index, no_api):
    q = "What are the management fee and carried interest terms?"
    result = draft_answer(q, index.retrieve(q, 1), today=TODAY)   # fund 1 terms reviewed 30 days ago
    assert result.cited == ["DDQ-209"] and result.stale == []


def test_stale_warning_only_counts_cited_answers(index, monkeypatch):
    """A stale answer that was retrieved but NOT cited does not trigger the warning."""
    q = "When was the business continuity plan last tested?"
    matches = index.retrieve(q, 1)
    assert "DDQ-113" in set(matches["answer_id"])               # stale firm BCP-test answer is retrieved
    fresh = matches[matches["answer_id"] != "DDQ-113"].iloc[0]["answer_id"]
    _fake_model(monkeypatch, f"We test the plan twice a year [{fresh}].")
    result = draft_answer(q, matches, api_key="sk-fake-key", today=TODAY)
    assert result.cited == [fresh] and result.stale == []


# ---------------- drafting and citations ----------------

def test_template_draft_cites_top_match(index, no_api):
    q = "Who is your fund administrator and auditor?"
    matches = index.retrieve(q, SC_ID)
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
    result = draft_answer(q, index.retrieve(q, SC_ID), api_key="sk-fake-key")
    assert result.status == "drafted" and result.cited == ["DDQ-030"]
    assert not result.source.startswith("template")


def test_ai_cannot_cite_another_funds_answer(index, monkeypatch):
    """Even if the model invents a citation to another fund's answer, it is rejected."""
    _fake_model(monkeypatch, "Our fee is 1.75% [DDQ-209].")      # fund 1's terms answer
    q = "What are the management fee and carried interest terms?"
    result = draft_answer(q, index.retrieve(q, 2), api_key="sk-fake-key")
    assert "AI draft rejected" in result.source and "DDQ-209" not in result.cited


@pytest.mark.parametrize("reply", ["NO_RELEVANT_ANSWER", "We do not have information on this."])
def test_ai_finding_no_relevant_answer_needs_human(index, monkeypatch, reply):
    """Keyword overlap can pass the threshold; if the model finds nothing relevant, a human answers."""
    _fake_model(monkeypatch, reply)
    q = "What is the fund's carbon footprint from business travel?"
    matches = index.retrieve(q, SC_ID)
    assert not needs_human(matches)          # passes the TF-IDF gate on shared words...
    result = draft_answer(q, matches, api_key="sk-fake-key")
    assert result.status == "needs_human"    # ...but is not pasted in as an irrelevant draft
    assert result.cited == []


def test_ai_draft_with_bad_citation_falls_back_to_template(index, monkeypatch):
    """If the model cites an answer it was not given, the draft is rejected for the template."""
    _fake_model(monkeypatch, "We use Calder Fund Services [DDQ-099].")
    q = "Who is your fund administrator and auditor?"
    result = draft_answer(q, index.retrieve(q, SC_ID), api_key="sk-fake-key")
    assert result.status == "drafted"
    assert "AI draft rejected" in result.source and "DDQ-099" in result.source
    assert "DDQ-099" not in result.cited


def test_database_has_no_cross_scope_foreign_ids(conn):
    """Every non-firm scope refers to a fund that exists."""
    bad = conn.execute("""SELECT answer_id FROM ddq_answers WHERE scope != 'Firm'
                          AND CAST(scope AS INTEGER) NOT IN (SELECT fund_id FROM funds)""").fetchall()
    assert bad == []
