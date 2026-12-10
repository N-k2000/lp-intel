from datetime import date

from lpintel import OUR_FIRM
from lpintel.briefs import build_context, context_to_prompt, estimate_tokens, generate_brief
from lpintel.quality import quality_score, run_checks

TODAY = date(2026, 12, 10)


def test_planted_issues_are_found(tables):
    issues = run_checks(tables, TODAY)
    text = " | ".join(issues["issue"])
    assert "Missing email" in text
    assert "Malformed email" in text
    assert "Impossible percentage" in text
    assert "Duplicate contact" in text
    assert "no expected size" in text
    assert issues.iloc[0]["severity"] == "High"   # sorted by severity
    assert 0 <= quality_score(tables, issues) <= 100


def test_brief_context_is_small_and_relevant(tables):
    ctx = build_context(tables, lp_id=1, fund_id=1, our_firm=OUR_FIRM)
    assert ctx["lp"]["name"] == tables["lps"].iloc[0]["name"]
    assert len(ctx["contacts"]) <= 3
    full = estimate_tokens("".join(df.to_csv() for df in tables.values()))
    assert estimate_tokens(context_to_prompt(ctx)) < full * 0.1   # >90% token reduction


def test_template_brief_without_api_key(tables, monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    ctx = build_context(tables, lp_id=6, fund_id=2, our_firm=OUR_FIRM)  # LP 6 has a planted missing value
    text, source = generate_brief(ctx)
    assert source.startswith("template")
    for section in ["### Snapshot", "### Fit for this fund", "### Data gaps to fix"]:
        assert section in text
    assert "Actual PE allocation is missing" in text
    for junk in ["$nan", "NaN", "Unknown%", "pe_actual_pct", "Does Unknown"]:   # no raw values leak through
        assert junk not in text


def test_ai_output_is_validated():
    import pytest
    from lpintel.briefs import BriefError, _validate
    with pytest.raises(BriefError, match="cut off"):
        _validate("### Snapshot\n- partial", "max_tokens")
    with pytest.raises(BriefError, match="missing sections"):
        _validate("### Snapshot\n- only one section", "end_turn")
