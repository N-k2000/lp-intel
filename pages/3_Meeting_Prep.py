import os
from datetime import date

import streamlit as st

from lpintel import OUR_FIRM, db
from lpintel.briefs import (DEFAULT_MODEL, SYSTEM_PROMPT, build_context, context_to_prompt,
                            estimate_tokens, generate_brief)
from lpintel.ui import get_conn, get_tables, header

header("Meeting Prep (AI)", "One-click brief for a coverage officer before an LP meeting")
t = get_tables()


def _secret_key():
    try:
        return st.secrets.get("ANTHROPIC_API_KEY")
    except Exception:
        return None


api_key = os.environ.get("ANTHROPIC_API_KEY") or _secret_key()

c1, c2 = st.columns(2)
lp_name = c1.selectbox("LP", sorted(t["lps"]["name"]))
fund_name = c2.selectbox("Fund", t["funds"][t["funds"]["status"] != "Closed"]["name"])
lp_id = int(t["lps"].loc[t["lps"]["name"] == lp_name, "lp_id"].iloc[0])
fund_id = int(t["funds"].loc[t["funds"]["name"] == fund_name, "fund_id"].iloc[0])

context = build_context(t, lp_id, fund_id, OUR_FIRM)
prompt = context_to_prompt(context)

full_dump_tokens = estimate_tokens("".join(df.to_csv() for df in t.values()))
sent_tokens = estimate_tokens(SYSTEM_PROMPT + prompt)
m1, m2, m3 = st.columns(3)
m1.metric("Tokens if we sent the whole CRM", f"{full_dump_tokens:,}")
m2.metric("Tokens actually sent", f"{sent_tokens:,}")
m3.metric("Reduction", f"{100 * (1 - sent_tokens / full_dump_tokens):.0f}%")

st.caption(f"Model: {DEFAULT_MODEL}" if api_key else
           "No ANTHROPIC_API_KEY set: briefs use the built-in template. Add a key to use the LLM.")

if st.button("Generate brief", type="primary"):
    with st.spinner("Writing brief..."):
        try:
            text, source = generate_brief(context, api_key=api_key)
        except Exception as e:  # network/auth errors should not crash the demo
            st.error(f"LLM call failed ({e}). Falling back to the template.")
            text, source = generate_brief(context, api_key=None)
    st.session_state["brief"] = (lp_id, text, source)

if "brief" in st.session_state and st.session_state["brief"][0] == lp_id:
    _, text, source = st.session_state["brief"]
    st.caption(f"Source: {source}")
    st.markdown(text)
    st.download_button("Download brief (.md)", text, f"brief_{lp_name.replace(' ', '_')}.md")

with st.expander("See exactly what is sent to the model"):
    st.code(SYSTEM_PROMPT, language="markdown")
    st.json(context)

st.divider()
st.subheader("Log a meeting")
with st.form("log_meeting", clear_on_submit=True):
    d = st.date_input("Date", value=date.today())
    who = st.text_input("Attendees")
    notes = st.text_area("Notes")
    if st.form_submit_button("Save meeting") and notes.strip():
        db.add_meeting(get_conn(), lp_id, d.isoformat(), who, notes.strip())
        st.success("Meeting saved. It will appear in the next brief.")
