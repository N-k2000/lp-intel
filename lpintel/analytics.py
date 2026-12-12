"""Pure calculation functions. No database or UI code here, so each one is easy to unit test."""

import pandas as pd

STAGES = ["Prospect", "Intro Meeting", "Due Diligence", "Soft Circle", "Committed", "Declined"]
OPEN_STAGES = ["Prospect", "Intro Meeting", "Due Diligence", "Soft Circle"]


def allocation_room(lps: pd.DataFrame) -> pd.DataFrame:
    """How far each LP sits from its private-equity policy target.

    gap_pct   = target % - actual %   (positive = under-allocated, so room to commit)
    room_musd = gap_pct x AUM, floored at 0. Rows with missing inputs get NaN, never a guess.
    """
    out = lps.copy()
    valid = (
        out["pe_target_pct"].between(0, 100)
        & out["pe_actual_pct"].between(0, 100)
        & out["aum_musd"].notna()
    )
    out["gap_pct"] = (out["pe_target_pct"] - out["pe_actual_pct"]).where(valid)
    out["room_musd"] = (out["gap_pct"].clip(lower=0) / 100 * out["aum_musd"]).where(valid)
    out["allocation_status"] = pd.cut(
        out["gap_pct"], bins=[-float("inf"), -1, 1, float("inf")],
        labels=["Over-allocated", "Near target", "Under-allocated"],
    ).astype(object).where(valid, "Unknown (bad data)")
    return out


def commitment_profile(commitments: pd.DataFrame, lp_id: int, our_firm: str) -> dict:
    """Summarize an LP's historical commitments: ticket size, strategy mix, relationship with us."""
    c = commitments[commitments["lp_id"] == lp_id]
    if c.empty:
        return dict(n=0, avg_ticket=None, total=0.0, by_strategy={}, with_us=0, last_vintage=None)
    return dict(
        n=len(c),
        avg_ticket=round(c["amount_musd"].mean(), 1),
        total=round(c["amount_musd"].sum(), 1),
        by_strategy=c.groupby("strategy")["amount_musd"].sum().round(1).sort_values(ascending=False).to_dict(),
        with_us=int((c["manager"] == our_firm).sum()),
        last_vintage=int(c["vintage"].max()),
    )


def fund_progress(pipeline: pd.DataFrame, funds: pd.DataFrame) -> pd.DataFrame:
    """Per fund: committed $, probability-weighted open pipeline $, and % of target covered."""
    p = pipeline.copy()
    p["expected_musd"] = p["expected_musd"].fillna(0)
    committed = p[p["stage"] == "Committed"].groupby("fund_id")["expected_musd"].sum()
    open_p = p[p["stage"].isin(OPEN_STAGES)]
    weighted = (open_p["expected_musd"] * open_p["probability"]).groupby(open_p["fund_id"]).sum()
    gross = open_p.groupby("fund_id")["expected_musd"].sum()

    out = funds.set_index("fund_id")[["name", "strategy", "target_musd", "status"]].copy()
    out["committed_musd"] = committed.reindex(out.index).fillna(0)
    out["open_pipeline_musd"] = gross.reindex(out.index).fillna(0)
    out["weighted_pipeline_musd"] = weighted.reindex(out.index).fillna(0).round(1)
    out["pct_committed"] = (out["committed_musd"] / out["target_musd"] * 100).round(1)
    out["pct_with_weighted"] = ((out["committed_musd"] + out["weighted_pipeline_musd"])
                                / out["target_musd"] * 100).round(1)
    return out.reset_index()


def stage_counts(pipeline: pd.DataFrame, fund_id: int | None = None) -> pd.DataFrame:
    p = pipeline if fund_id is None else pipeline[pipeline["fund_id"] == fund_id]
    counts = p["stage"].value_counts().reindex(STAGES, fill_value=0)
    dollars = p.groupby("stage")["expected_musd"].sum().reindex(STAGES, fill_value=0)
    return pd.DataFrame({"stage": STAGES, "lps": counts.values, "expected_musd": dollars.values})


def prospect_scores(lps: pd.DataFrame, commitments: pd.DataFrame, pipeline: pd.DataFrame,
                    fund_id: int, fund_strategy: str, our_firm: str) -> pd.DataFrame:
    """Rank LPs NOT yet in this fund's pipeline. Transparent, additive score out of 100:

      40 pts  room under PE target (scaled to the largest room in the set)
      30 pts  has committed to this strategy before
      20 pts  existing relationship (has committed to one of our funds)
      10 pts  ticket size is meaningful (avg past ticket >= $25M)
    """
    room = allocation_room(lps)
    already = set(pipeline.loc[pipeline["fund_id"] == fund_id, "lp_id"])
    cand = room[~room["lp_id"].isin(already)].copy()

    strat_lps = set(commitments.loc[commitments["strategy"] == fund_strategy, "lp_id"])
    our_lps = set(commitments.loc[commitments["manager"] == our_firm, "lp_id"])
    avg_ticket = commitments.groupby("lp_id")["amount_musd"].mean()

    max_room = cand["room_musd"].max()
    cand["room_pts"] = (cand["room_musd"].fillna(0) / max_room * 40) if max_room and max_room > 0 else 0
    cand["strategy_pts"] = cand["lp_id"].isin(strat_lps) * 30
    cand["relationship_pts"] = cand["lp_id"].isin(our_lps) * 20
    cand["avg_ticket_musd"] = cand["lp_id"].map(avg_ticket).round(1)
    cand["ticket_pts"] = (cand["avg_ticket_musd"].fillna(0) >= 25) * 10
    cand["score"] = (cand["room_pts"] + cand["strategy_pts"] + cand["relationship_pts"]
                     + cand["ticket_pts"]).round(0)
    cols = ["lp_id", "name", "lp_type", "region", "room_musd", "avg_ticket_musd",
            "room_pts", "strategy_pts", "relationship_pts", "ticket_pts", "score"]
    return cand[cols].sort_values("score", ascending=False).reset_index(drop=True)


def changed_rows(original: pd.DataFrame, edited: pd.DataFrame) -> pd.Series:
    """Boolean mask over `edited`'s rows: True where any value differs from `original` (same index).

    Blank cells (NaN/None/"") count as equal. Both frames are cast to object before filling blanks,
    because filling a numeric column with "" is deprecated in pandas and will raise in a future version.
    """
    before = original.loc[edited.index].astype(object).fillna("")
    after = edited.astype(object).fillna("")
    return (after != before).any(axis=1)
