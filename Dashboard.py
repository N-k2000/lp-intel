"""Home: fundraising dashboard. Run with:  streamlit run Dashboard.py"""

from datetime import date

import streamlit as st

from lpintel import OUR_FIRM
from lpintel.analytics import fund_progress, stage_counts
from lpintel.quality import quality_score, run_checks
from lpintel.ui import get_tables, header, money

header("Fundraising Dashboard", f"{OUR_FIRM} - Investor Relations")
t = get_tables()

prog = fund_progress(t["pipeline"], t["funds"])
issues = run_checks(t, date.today())

c1, c2, c3, c4 = st.columns(4)
c1.metric("LPs tracked", len(t["lps"]))
c2.metric("Open pipeline", money(prog["open_pipeline_musd"].sum()))
c3.metric("Committed (active funds)", money(prog.loc[prog["status"] != "Closed", "committed_musd"].sum()))
c4.metric("Data quality score", f"{quality_score(t, issues)}/100",
          help="Based on rule checks across LPs, contacts and pipeline. See the Data Quality page.")

st.subheader("Progress to target by fund")
for _, f in prog[prog["status"] != "Closed"].iterrows():
    st.markdown(f"**{f['name']}** ({f['strategy']}, {f['status']}): "
                f"committed {money(f['committed_musd'])} of {money(f['target_musd'])} target; "
                f"with probability-weighted pipeline {f['pct_with_weighted']}%")
    st.progress(min(1.0, f["pct_with_weighted"] / 100))

st.subheader("Pipeline by stage")
fund_names = {"All funds": None} | dict(zip(t["funds"]["name"], t["funds"]["fund_id"]))
choice = st.selectbox("Fund", list(fund_names))
sc = stage_counts(t["pipeline"], fund_names[choice])
st.bar_chart(sc.set_index("stage")["expected_musd"], y_label="Expected commitments ($M)",
             x_label="Stage", horizontal=False)
st.dataframe(sc, hide_index=True, width="stretch")

st.caption("Pages: LP Explorer · Pipeline · Meeting Prep (AI) · Data Quality")
