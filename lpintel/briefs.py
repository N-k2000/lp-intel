"""AI meeting-prep briefs.

Token-conscious design (the same ideas used in production copilots):
  1. Retrieve only what matters: one LP, one fund, its top contacts, recent meetings,
     a commitment summary. Never the whole database.
  2. Compress: send a compact key/value context, not raw tables.
  3. Constrain output: fixed sections and a word limit, since output tokens cost the most.
  4. Cache-friendly: the static system prompt is identical on every call.
If no API key is set, a deterministic template brief is produced, so the app always works.
"""

import json
import os

import pandas as pd

from .analytics import allocation_room, commitment_profile

DEFAULT_MODEL = os.environ.get("LPINTEL_MODEL", "claude-sonnet-5-5")

SYSTEM_PROMPT = """You are an investor-relations analyst at a private investment firm.
Write a one-page meeting-prep brief for a coverage officer meeting a limited partner (LP).
Use ONLY the facts in the provided context. If something is unknown, say "Unknown" - never invent figures.
Format in Markdown with exactly these sections:
## Snapshot (3 bullets)
## Relationship & history (3 bullets)
## Fit for this fund (3 bullets, include allocation room)
## Talking points (3 bullets)
## Questions to ask (3 bullets)
## Data gaps to fix (bullets, or "None")
Keep it under 300 words."""


def build_context(tables: dict, lp_id: int, fund_id: int, our_firm: str,
                  max_contacts: int = 3, max_meetings: int = 3) -> dict:
    lps = allocation_room(tables["lps"])
    lp = lps[lps["lp_id"] == lp_id].iloc[0]
    fund = tables["funds"][tables["funds"]["fund_id"] == fund_id].iloc[0]
    contacts = tables["contacts"][tables["contacts"]["lp_id"] == lp_id] \
        .drop_duplicates(subset=["name", "email"]) \
        .sort_values("last_verified", ascending=False).head(max_contacts)
    meetings = tables["meetings"][tables["meetings"]["lp_id"] == lp_id] \
        .sort_values("date", ascending=False).head(max_meetings)
    pipe = tables["pipeline"][(tables["pipeline"]["lp_id"] == lp_id)
                              & (tables["pipeline"]["fund_id"] == fund_id)]
    prof = commitment_profile(tables["commitments"], lp_id, our_firm)

    def clean(v):
        if v is None or (isinstance(v, float) and pd.isna(v)):
            return "Unknown"
        return round(v, 1) if isinstance(v, float) else v

    return {
        "lp": {k: clean(lp[k]) for k in ["name", "lp_type", "region", "hq_city", "aum_musd",
                                         "pe_target_pct", "pe_actual_pct", "gap_pct", "room_musd",
                                         "allocation_status", "consultant", "last_updated"]},
        "fund": {k: clean(fund[k]) for k in ["name", "strategy", "vintage", "target_musd", "status"]},
        "our_firm": our_firm,
        "commitment_history": prof,
        "current_pipeline": (pipe[["stage", "expected_musd", "probability", "owner", "next_step"]]
                             .to_dict("records")[0] if not pipe.empty else "Not in pipeline"),
        "contacts": [{k: clean(c[k]) for k in ["name", "title", "email", "last_verified"]}
                     for _, c in contacts.iterrows()],
        "recent_meetings": [{"date": m["date"], "notes": m["notes"]} for _, m in meetings.iterrows()],
    }


def context_to_prompt(context: dict) -> str:
    return "Context (JSON):\n" + json.dumps(context, separators=(",", ":"), default=str)


def estimate_tokens(text: str) -> int:
    """Rough rule of thumb: ~4 characters per token for English/JSON."""
    return max(1, len(text) // 4)


def _m(v) -> str:
    return f"${v:,.0f}M" if isinstance(v, (int, float)) else "Unknown"


def template_brief(c: dict) -> str:
    lp, fund, h = c["lp"], c["fund"], c["commitment_history"]
    room_txt = _m(c["lp"]["room_musd"])
    pipe = c["current_pipeline"]
    pipe_txt = (f"{pipe['stage']} - expected {_m(pipe['expected_musd'])}, owner {pipe['owner']}"
                if isinstance(pipe, dict) else pipe)
    strat_hist = h["by_strategy"].get(fund["strategy"], 0) if h["n"] else 0
    derived = {"gap_pct", "room_musd"}
    gaps = [f"{k} missing" for k, v in lp.items() if v == "Unknown" and k not in derived]
    gaps += [f"Contact {x['name']}: {k} missing" for x in c["contacts"] for k, v in x.items() if v == "Unknown"]
    status = lp["allocation_status"]
    fit_txt = (" (confirm AUM and allocation figures first: data is incomplete)" if status.startswith("Unknown")
               else f" and how it fits their {status.lower()} private equity position")
    contacts = "; ".join(f"{x['name']} ({x['title']})" for x in c["contacts"]) or "None on file"
    last_meeting = c["recent_meetings"][0] if c["recent_meetings"] else None

    return f"""## Snapshot
- **{lp['name']}**: {lp['lp_type']}, {lp['hq_city']} ({lp['region']}). AUM {_m(lp['aum_musd'])}.
- Private equity: target {lp['pe_target_pct']}% vs actual {lp['pe_actual_pct']}% -> **{lp['allocation_status']}**.
- Consultant: {lp['consultant']}.

## Relationship & history
- {h['n']} commitments on file, avg ticket {_m(h['avg_ticket'])}, latest vintage {h['last_vintage']}.
- Commitments to {c['our_firm']}: {h['with_us']}.
- Current status for {fund['name']}: {pipe_txt}.

## Fit for this fund
- Fund: {fund['name']} ({fund['strategy']}, target {_m(fund['target_musd'])}, {fund['status']}).
- Estimated room under PE target: **{room_txt}**.
- Past {fund['strategy']} commitments: {_m(strat_hist)}.

## Talking points
- Lead with {fund['strategy']} track record{fit_txt}.
- Key contacts: {contacts}.
- Last meeting ({last_meeting['date'] if last_meeting else 'n/a'}): {last_meeting['notes'] if last_meeting else 'No meetings logged.'}

## Questions to ask
- What is your pacing plan for {fund['vintage']} commitments?
- Does {lp['consultant']} need to review before IC?
- What ticket size and close timing are realistic?

## Data gaps to fix
{chr(10).join('- ' + g for g in gaps) if gaps else '- None'}
"""


def generate_brief(context: dict, api_key: str | None = None, model: str = DEFAULT_MODEL) -> tuple[str, str]:
    """Return (markdown, source). Uses the Anthropic API if a key is available, else the template."""
    api_key = api_key or os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        return template_brief(context), "template (no API key set)"
    import anthropic

    client = anthropic.Anthropic(api_key=api_key)
    msg = client.messages.create(
        model=model,
        max_tokens=700,  # constrain output length
        system=[{"type": "text", "text": SYSTEM_PROMPT, "cache_control": {"type": "ephemeral"}}],
        messages=[{"role": "user", "content": context_to_prompt(context)}],
    )
    text = "".join(b.text for b in msg.content if b.type == "text")
    usage = f"{msg.usage.input_tokens} in / {msg.usage.output_tokens} out tokens"
    return text, f"{model} ({usage})"
