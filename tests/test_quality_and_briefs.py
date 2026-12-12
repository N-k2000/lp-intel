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


# ---------- hallucination check ----------

def test_template_briefs_fully_verify(tables, monkeypatch):
    """The template only uses context figures, so every LP/fund brief must verify cleanly."""
    from lpintel.briefs import verify_brief
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    for lp_id in tables["lps"]["lp_id"]:
        for fund_id in tables["funds"]["fund_id"]:
            ctx = build_context(tables, lp_id=int(lp_id), fund_id=int(fund_id), our_firm=OUR_FIRM)
            text, _ = generate_brief(ctx)
            result = verify_brief(text, ctx)
            assert result["checked"] > 0
            assert result["unverified"] == [], (lp_id, fund_id, result)


def test_fake_figures_are_flagged(tables, monkeypatch):
    from lpintel.briefs import verify_brief
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    ctx = build_context(tables, lp_id=1, fund_id=2, our_firm=OUR_FIRM)
    text, _ = generate_brief(ctx)
    tampered = text.replace("### Talking points",
                            "### Talking points\n- They committed $777M to credit last year at a 42.5% IRR.")
    result = verify_brief(tampered, ctx)
    assert "$777M" in result["unverified"]
    assert "42.5%" in result["unverified"]
    assert len(result["unverified"]) == 2   # the real figures still verify


def test_verification_allows_rounding_but_not_wrong_numbers():
    from lpintel.briefs import verify_brief
    ctx = {"lp": {"room": "$1.9B", "aum": "$278M", "target": "10.8%", "gap": "+1.7 pts"},
           "pipeline": {"probability": "20%"}}
    ok = ("Room of $1.9B (about $2B, or $1,897M; $1.9 billion), ticket $278 million, "
          "target 10.8% (roughly 11%), a 1.7% gap, 20 percent probability.")
    assert verify_brief(ok, ctx) == {"checked": 9, "unverified": []}
    bad = "Room of $1.8B, ticket $280M, target 10.6%, probability 25%."
    assert verify_brief(bad, ctx)["unverified"] == ["$1.8B", "$280M", "10.6%", "25%"]


def test_brief_without_figures_verifies():
    from lpintel.briefs import verify_brief
    assert verify_brief("### Snapshot\n- No figures here, just 2026 and 3 contacts.", {}) == \
        {"checked": 0, "unverified": []}
