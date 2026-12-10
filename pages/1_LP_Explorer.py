import streamlit as st

from lpintel import OUR_FIRM
from lpintel.analytics import allocation_room, commitment_profile, prospect_scores
from lpintel.ui import get_tables, header, money

header("LP Explorer", "Allocation analysis, commitment history and prospect ranking")
t = get_tables()
lps = allocation_room(t["lps"])

tab_list, tab_profile, tab_rank = st.tabs(["All LPs", "LP profile", "Prospect ranking"])

with tab_list:
    c1, c2, c3 = st.columns(3)
    types = c1.multiselect("LP type", sorted(lps["lp_type"].unique()))
    regions = c2.multiselect("Region", sorted(lps["region"].unique()))
    status = c3.multiselect("Allocation status", sorted(lps["allocation_status"].unique()))
    view = lps
    if types:
        view = view[view["lp_type"].isin(types)]
    if regions:
        view = view[view["region"].isin(regions)]
    if status:
        view = view[view["allocation_status"].isin(status)]
    st.dataframe(
        view[["name", "lp_type", "region", "aum_musd", "pe_target_pct", "pe_actual_pct",
              "gap_pct", "room_musd", "allocation_status", "consultant"]]
        .sort_values("room_musd", ascending=False),
        hide_index=True, width="stretch",
        column_config={"aum_musd": st.column_config.NumberColumn("AUM ($M)", format="%.0f"),
                       "room_musd": st.column_config.NumberColumn("PE room ($M)", format="%.0f"),
                       "gap_pct": st.column_config.NumberColumn("Gap (pts)", format="%.1f")})
    st.download_button("Download CSV", view.to_csv(index=False), "lps.csv", "text/csv")

with tab_profile:
    name = st.selectbox("Choose an LP", sorted(lps["name"]))
    lp = lps[lps["name"] == name].iloc[0]
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("AUM", money(lp["aum_musd"]))
    c2.metric("PE target / actual", f"{lp['pe_target_pct']}% / {lp['pe_actual_pct']}%")
    c3.metric("Room under target", money(lp["room_musd"]))
    c4.metric("Status", lp["allocation_status"])

    prof = commitment_profile(t["commitments"], int(lp["lp_id"]), OUR_FIRM)
    st.markdown(f"**{prof['n']} commitments** on file · avg ticket {money(prof['avg_ticket'])} · "
                f"{prof['with_us']} with {OUR_FIRM} · latest vintage {prof['last_vintage']}")
    left, right = st.columns(2)
    with left:
        st.markdown("**Commitment history**")
        st.dataframe(t["commitments"][t["commitments"]["lp_id"] == lp["lp_id"]]
                     .drop(columns=["commitment_id", "lp_id"]).sort_values("vintage", ascending=False),
                     hide_index=True, width="stretch")
    with right:
        st.markdown("**Contacts**")
        st.dataframe(t["contacts"][t["contacts"]["lp_id"] == lp["lp_id"]]
                     .drop(columns=["contact_id", "lp_id"]), hide_index=True, width="stretch")
        st.markdown("**Meeting notes**")
        m = t["meetings"][t["meetings"]["lp_id"] == lp["lp_id"]].sort_values("date", ascending=False)
        for _, row in m.iterrows():
            st.markdown(f"- *{row['date']}* ({row['attendees']}): {row['notes']}")
        if m.empty:
            st.caption("No meetings logged.")

with tab_rank:
    st.markdown("LPs **not yet in a fund's pipeline**, ranked by a transparent score "
                "(room under target 40 · strategy history 30 · existing relationship 20 · ticket size 10).")
    raising = t["funds"][t["funds"]["status"] != "Closed"]
    fname = st.selectbox("Fund", raising["name"])
    f = raising[raising["name"] == fname].iloc[0]
    ranked = prospect_scores(t["lps"], t["commitments"], t["pipeline"], int(f["fund_id"]),
                             f["strategy"], OUR_FIRM)
    st.dataframe(ranked.drop(columns=["lp_id"]).head(15), hide_index=True, width="stretch",
                 column_config={"room_musd": st.column_config.NumberColumn("Room ($M)", format="%.0f"),
                                "room_pts": st.column_config.NumberColumn(format="%.0f"),
                                "score": st.column_config.ProgressColumn(min_value=0, max_value=100, format="%.0f")})
