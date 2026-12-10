from datetime import date

import streamlit as st

from lpintel.quality import completeness, quality_score, run_checks
from lpintel.ui import get_tables, header

header("Data Quality", "Rule-based checks on the CRM data that feeds every other page")
t = get_tables()
issues = run_checks(t, date.today())

c1, c2, c3, c4 = st.columns(4)
c1.metric("Quality score", f"{quality_score(t, issues)}/100")
c2.metric("High", int((issues["severity"] == "High").sum()))
c3.metric("Medium", int((issues["severity"] == "Medium").sum()))
c4.metric("Low", int((issues["severity"] == "Low").sum()))

sev = st.multiselect("Severity", ["High", "Medium", "Low"], default=["High", "Medium"])
tbl = st.multiselect("Table", sorted(issues["table"].unique()))
view = issues[issues["severity"].isin(sev)]
if tbl:
    view = view[view["table"].isin(tbl)]
st.dataframe(view, hide_index=True, width="stretch")
st.download_button("Download issue list (CSV)", view.to_csv(index=False), "data_quality_issues.csv")

st.subheader("Field completeness")
left, right = st.columns(2)
left.markdown("**LPs**")
left.dataframe(completeness(t["lps"], ["aum_musd", "pe_target_pct", "pe_actual_pct", "consultant"]),
               hide_index=True, width="stretch",
               column_config={"pct_complete": st.column_config.ProgressColumn(min_value=0, max_value=100, format="%.1f%%")})
right.markdown("**Contacts**")
right.dataframe(completeness(t["contacts"], ["email", "title", "phone", "last_verified"]),
                hide_index=True, width="stretch",
                column_config={"pct_complete": st.column_config.ProgressColumn(min_value=0, max_value=100, format="%.1f%%")})
st.caption("Note: a missing consultant can be legitimate (not every LP uses one). That is why it is reported "
           "as completeness, not flagged as an error.")
