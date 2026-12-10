from datetime import date

import streamlit as st

from lpintel import db
from lpintel.analytics import STAGES
from lpintel.ui import get_conn, get_tables, header

header("Pipeline", "Edit stage, size, probability and next step; changes save to the database")
t = get_tables()

p = (t["pipeline"]
     .merge(t["lps"][["lp_id", "name", "lp_type"]], on="lp_id")
     .merge(t["funds"][["fund_id", "name"]].rename(columns={"name": "fund"}), on="fund_id"))

c1, c2 = st.columns(2)
fund = c1.selectbox("Fund", ["All"] + sorted(p["fund"].unique()))
owner = c2.selectbox("Coverage officer", ["All"] + sorted(p["owner"].dropna().unique()))
if fund != "All":
    p = p[p["fund"] == fund]
if owner != "All":
    p = p[p["owner"] == owner]

cols = ["pipeline_id", "name", "lp_type", "fund", "stage", "expected_musd", "probability",
        "owner", "next_step", "updated"]
edited = st.data_editor(
    p[cols].sort_values(["fund", "stage"]), hide_index=True, width="stretch",
    disabled=["pipeline_id", "name", "lp_type", "fund", "owner", "updated"],
    column_config={
        "stage": st.column_config.SelectboxColumn(options=STAGES, required=True),
        "expected_musd": st.column_config.NumberColumn("Expected ($M)", min_value=0, format="%.0f"),
        "probability": st.column_config.NumberColumn(min_value=0.0, max_value=1.0, step=0.05),
    }, key="pipeline_editor")

original = p.set_index("pipeline_id")[["stage", "expected_musd", "probability", "next_step"]]
changed = edited.set_index("pipeline_id")[["stage", "expected_musd", "probability", "next_step"]]
diff = changed[(changed.fillna("") != original.loc[changed.index].fillna("")).any(axis=1)]

st.write(f"{len(diff)} unsaved change(s)")
if st.button("Save changes", disabled=diff.empty, type="primary"):
    conn = get_conn()
    for pid, r in diff.iterrows():
        db.update_pipeline_row(conn, int(pid), r["stage"], r["expected_musd"], r["probability"],
                               r["next_step"] or "", date.today().isoformat())
    st.success(f"Saved {len(diff)} row(s).")
    st.rerun()
