import pandas as pd

from lpintel import OUR_FIRM
from lpintel.analytics import allocation_room, fund_progress, prospect_scores


def test_allocation_room_math():
    lps = pd.DataFrame({"lp_id": [1, 2, 3], "aum_musd": [10_000, 10_000, 10_000],
                        "pe_target_pct": [12.0, 10.0, 10.0], "pe_actual_pct": [10.0, 13.0, 10.5]})
    out = allocation_room(lps).set_index("lp_id")
    assert out.loc[1, "room_musd"] == 200          # 2 pts of $10B
    assert out.loc[2, "room_musd"] == 0            # over-allocated -> no room, not negative
    assert out.loc[1, "allocation_status"] == "Under-allocated"
    assert out.loc[2, "allocation_status"] == "Over-allocated"
    assert out.loc[3, "allocation_status"] == "Near target"


def test_bad_data_is_not_guessed():
    lps = pd.DataFrame({"lp_id": [1, 2], "aum_musd": [None, 5_000],
                        "pe_target_pct": [10.0, 140.0], "pe_actual_pct": [8.0, 9.0]})
    out = allocation_room(lps)
    assert out["room_musd"].isna().all()
    assert (out["allocation_status"] == "Unknown (bad data)").all()


def test_fund_progress_weighting():
    funds = pd.DataFrame({"fund_id": [1], "name": ["F"], "strategy": ["Buyout"],
                          "target_musd": [1000.0], "status": ["Fundraising"]})
    pipe = pd.DataFrame({"fund_id": [1, 1, 1], "stage": ["Committed", "Soft Circle", "Declined"],
                         "expected_musd": [300.0, 200.0, 500.0], "probability": [1.0, 0.75, 0.0]})
    row = fund_progress(pipe, funds).iloc[0]
    assert row["committed_musd"] == 300
    assert row["weighted_pipeline_musd"] == 150     # 200 x 0.75; declined excluded
    assert row["pct_with_weighted"] == 45.0


def test_prospects_exclude_existing_pipeline(tables):
    ranked = prospect_scores(tables["lps"], tables["commitments"], tables["pipeline"], 1, "Buyout", OUR_FIRM)
    in_pipe = set(tables["pipeline"].loc[tables["pipeline"]["fund_id"] == 1, "lp_id"])
    assert not set(ranked["lp_id"]) & in_pipe
    assert ranked["score"].between(0, 100).all()
    assert ranked["score"].is_monotonic_decreasing
