"""AI meeting-prep briefs.

Token-conscious design (the same ideas used in production copilots):
  1. Retrieve only what matters: one LP, one fund, its top contacts, recent meetings,
     a commitment summary. Never the whole database.
  2. Compress: send a compact key/value context, not raw tables.
  3. Pre-format: money, percentages and missing values are rendered once, here, so the
     model copies clean figures ("$1.9B", "Not on file") instead of inventing its own style.
  4. Constrain output: fixed sections and a word limit, since output tokens cost the most.
  5. Cache-friendly: the static system prompt is identical on every call.
If no API key is set (or the AI output fails validation), a deterministic template brief
is produced, so the app always works.
"""

import json
import os
import re
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

import pandas as pd

from .analytics import allocation_room, commitment_profile

DEFAULT_MODEL = os.environ.get("LPINTEL_MODEL", "claude-sonnet-5-5")
MAX_OUTPUT_TOKENS = 2500  # headroom so a ~350-word brief is never cut off mid-section
NA = "Not on file"

SECTIONS = ["Snapshot", "Relationship & history", "Fit for this fund",
            "Talking points", "Questions to ask", "Data gaps to fix"]

SYSTEM_PROMPT = """You are a senior investor-relations analyst at a private investment firm.
Write a concise meeting-prep brief for a coverage officer who is about to meet a limited partner (LP).

Rules:
- Use only facts from the context JSON. Never invent figures, names, dates or opinions about the LP.
- Figures are already formatted (for example "$1.9B", "10.8%", "+1.7 pts"). Reuse them exactly.
- Where a value is "Not on file", say so in plain words (for example "No consultant on file").
  Never write "Unknown", "N/A", "NaN", placeholders or empty bullets.
- Do not do your own arithmetic or compare figures beyond what the context states
  (room_under_target and gap_to_target are already calculated).
- Never show raw field names (such as pe_actual_pct) or JSON.
- Write about the LP in the third person; refer to our firm by name.
- Each bullet is one or two complete sentences. Bold at most one key figure per section.
- Professional, neutral tone. No emoji, exclamation marks, preamble or sign-off.

Output Markdown with exactly these six sections, in this order. Each heading is on its own line,
followed by exactly three bullets ("- "), except the last section:
### Snapshot
### Relationship & history
### Fit for this fund
### Talking points
### Questions to ask
### Data gaps to fix
Under "Data gaps to fix", give one bullet per item in data_gaps, or the single bullet
"- None identified." if data_gaps is empty.
Start directly with "### Snapshot". Keep the whole brief under 350 words."""


# ---------- formatting helpers ----------

def _missing(v) -> bool:
    if v is None:
        return True
    if isinstance(v, str):
        return not v.strip()
    try:
        return bool(pd.isna(v))
    except (TypeError, ValueError):
        return False


def fmt_money(musd) -> str:
    """Millions of USD -> '$278M' or '$111.6B'."""
    if _missing(musd):
        return NA
    v = float(musd)
    return f"${v / 1000:,.1f}B" if abs(v) >= 1000 else f"${v:,.0f}M"


def fmt_pct(v) -> str:
    return NA if _missing(v) else f"{float(v):.1f}%"


def fmt_text(v) -> str:
    return NA if _missing(v) else str(v).strip()


def fmt_date(v) -> str:
    """'2026-08-18' -> '18 Aug 2026'."""
    if _missing(v):
        return NA
    d = pd.to_datetime(v, errors="coerce")
    return str(v) if pd.isna(d) else f"{d.day} {d:%b %Y}"


LP_FIELD_LABELS = {
    "lp_type": "LP type", "region": "Region", "hq_city": "HQ city", "aum_musd": "AUM",
    "pe_target_pct": "PE target allocation", "pe_actual_pct": "Actual PE allocation",
    "consultant": "Investment consultant",
}


def _data_gaps(lp, contacts: pd.DataFrame, pipe: pd.DataFrame) -> list[str]:
    """Human-readable list of what is missing or invalid for this LP."""
    gaps = []
    for field, label in LP_FIELD_LABELS.items():
        v = lp[field]
        if _missing(v):
            gaps.append(f"{label} is missing")
        elif field in ("pe_target_pct", "pe_actual_pct") and not 0 <= float(v) <= 100:
            gaps.append(f"{label} of {float(v):.1f}% is outside the valid 0-100% range")
    if contacts.empty:
        gaps.append("No contacts on file")
    for _, c in contacts.iterrows():
        if _missing(c["email"]):
            gaps.append(f"Email address missing for {fmt_text(c['name'])}")
        elif "@" not in str(c["email"]) or "." not in str(c["email"]).split("@")[-1]:
            gaps.append(f"Email address for {fmt_text(c['name'])} looks malformed")
    if not pipe.empty and _missing(pipe.iloc[0]["expected_musd"]):
        gaps.append("Expected commitment size missing from the pipeline record")
    return gaps


# ---------- context ----------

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

    if pipe.empty:
        pipeline_ctx = "Not in pipeline"
    else:
        p = pipe.iloc[0]
        pipeline_ctx = {
            "stage": fmt_text(p["stage"]),
            "expected_size": fmt_money(p["expected_musd"]),
            "probability": NA if _missing(p["probability"]) else f"{float(p['probability']):.0%}",
            "owner": fmt_text(p["owner"]),
            "next_step": fmt_text(p["next_step"]),
        }

    by_strategy = prof["by_strategy"]
    return {
        "lp": {
            "name": fmt_text(lp["name"]),
            "lp_type": fmt_text(lp["lp_type"]),
            "region": fmt_text(lp["region"]),
            "hq_city": fmt_text(lp["hq_city"]),
            "aum": fmt_money(lp["aum_musd"]),
            "pe_target": fmt_pct(lp["pe_target_pct"]),
            "pe_actual": fmt_pct(lp["pe_actual_pct"]),
            "gap_to_target": NA if _missing(lp["gap_pct"]) else f"{float(lp['gap_pct']):+.1f} pts",
            "room_under_target": fmt_money(lp["room_musd"]),
            "allocation_status": fmt_text(lp["allocation_status"]),
            "consultant": fmt_text(lp["consultant"]),
            "record_last_updated": fmt_date(lp["last_updated"]),
        },
        "fund": {
            "name": fmt_text(fund["name"]),
            "strategy": fmt_text(fund["strategy"]),
            "vintage": fmt_text(fund["vintage"]),
            "target_size": fmt_money(fund["target_musd"]),
            "status": fmt_text(fund["status"]),
        },
        "our_firm": our_firm,
        "commitment_history": {
            "commitments_on_file": prof["n"],
            "total_committed": fmt_money(prof["total"]) if prof["n"] else NA,
            "average_ticket": fmt_money(prof["avg_ticket"]),
            "by_strategy": {k: fmt_money(v) for k, v in by_strategy.items()},
            "prior_commitments_to_this_strategy": fmt_money(by_strategy[fund["strategy"]])
            if fund["strategy"] in by_strategy else "None on file",
            "commitments_with_our_firm": prof["with_us"],
            "latest_vintage": fmt_text(prof["last_vintage"]),
        },
        "current_pipeline": pipeline_ctx,
        "contacts": [{"name": fmt_text(c["name"]), "title": fmt_text(c["title"]),
                      "email": fmt_text(c["email"]), "last_verified": fmt_date(c["last_verified"])}
                     for _, c in contacts.iterrows()],
        "recent_meetings": [{"date": fmt_date(m["date"]), "notes": fmt_text(m["notes"])}
                            for _, m in meetings.iterrows()],
        "data_gaps": _data_gaps(lp, contacts, pipe),
    }


def context_to_prompt(context: dict) -> str:
    return "Context (JSON):\n" + json.dumps(context, separators=(",", ":"), default=str)


def estimate_tokens(text: str) -> int:
    """Rough rule of thumb: ~4 characters per token for English/JSON."""
    return max(1, len(text) // 4)


# ---------- template brief (no API key, or AI output rejected) ----------

def _plural(n: int, word: str) -> str:
    return f"{n} {word}{'' if n == 1 else 's'}"


def template_brief(c: dict) -> str:
    lp, fund, h, firm = c["lp"], c["fund"], c["commitment_history"], c["our_firm"]
    status = lp["allocation_status"]
    known_status = status in ("Under-allocated", "Near target", "Over-allocated")
    pipe = c["current_pipeline"]
    meeting = c["recent_meetings"][0] if c["recent_meetings"] else None
    mix = ", ".join(f"{k} ({v})" for k, v in h["by_strategy"].items())
    prior_strategy = h["prior_commitments_to_this_strategy"]
    has_strategy_history = prior_strategy != "None on file"

    # Snapshot
    location = ", ".join(x for x in (lp["hq_city"], lp["region"]) if x != NA) or "an unrecorded location"
    aum = f"with {lp['aum']} in AUM" if lp["aum"] != NA else "with AUM not on file"
    phrasing = {"Under-allocated": "Under-allocated to private equity",
                "Near target": "Near its private equity target",
                "Over-allocated": "Over-allocated to private equity"}
    if known_status:
        alloc = (f"{phrasing[status]}: {lp['pe_actual']} actual against a "
                 f"{lp['pe_target']} target ({lp['gap_to_target']}).")
    else:
        known = [f"{label} {v}" for label, v in (("target", lp["pe_target"]), ("actual", lp["pe_actual"]))
                 if v != NA]
        alloc = ("Private equity allocation cannot be assessed from current data"
                 + (f" ({', '.join(known)} on file)" if known else "")
                 + "; confirm figures before discussing sizing.")
    people = "; ".join(f"{x['name']} ({x['title']})" for x in c["contacts"]) or "none on file"
    consultant = (f"advised by {lp['consultant']}" if lp["consultant"] != NA
                  else "no investment consultant on file")

    # Relationship & history
    if h["commitments_on_file"]:
        history = (f"{_plural(h['commitments_on_file'], 'commitment')} on file totaling "
                   f"{h['total_committed']} (average ticket {h['average_ticket']}), most recently "
                   f"in the {h['latest_vintage']} vintage.")
    else:
        history = "No prior fund commitments on file."
    with_us = (f"{_plural(h['commitments_with_our_firm'], 'prior commitment')} to {firm}, "
               f"so this is an existing relationship." if h["commitments_with_our_firm"]
               else f"No prior commitments to {firm}; this would be a new relationship.")
    if isinstance(pipe, dict):
        pipeline = (f"{fund['name']} pipeline: **{pipe['stage']}** stage, {pipe['probability']} "
                    f"probability, expected size {pipe['expected_size'].lower() if pipe['expected_size'] == NA else pipe['expected_size']}. "
                    f"Owner {pipe['owner']}; next step: {pipe['next_step'].rstrip('.')}.")
    else:
        pipeline = f"Not yet in the {fund['name']} pipeline."

    # Fit for this fund
    fund_line = (f"{fund['name']} is a {fund['vintage']}-vintage {fund['strategy']} fund targeting "
                 f"{fund['target_size']}, currently {fund['status'].lower()}.")
    if status == "Under-allocated":
        room = f"Estimated room under their PE target: **{lp['room_under_target']}**."
    elif status == "Near target":
        room = "Close to their PE target, so new commitments may depend on distributions or pacing."
    elif status == "Over-allocated":
        room = "Over their PE target, so there is little room for new commitments in the near term."
    else:
        room = "Allocation room cannot be estimated until the PE allocation data is corrected."
    strategy_fit = (f"Has committed {prior_strategy} to {fund['strategy']} previously."
                    if has_strategy_history else
                    f"No prior {fund['strategy']} commitments on file"
                    + (f"; existing exposure is {mix}." if mix else "."))

    # Talking points
    tp_strategy = (f"Build on their existing {fund['strategy']} exposure and show how {fund['name']} extends it."
                   if has_strategy_history else
                   f"Position {fund['strategy']} as diversification alongside their current portfolio.")
    tp_relationship = (f"Reference the existing relationship with {firm} and performance on prior funds."
                       if h["commitments_with_our_firm"] else
                       f"Introduce {firm}, the team and the track record behind {fund['name']}.")
    tp_meeting = (f"Follow up on the {meeting['date']} meeting: {meeting['notes'].rstrip('.')}."
                  if meeting else "No previous meetings logged; use this one to establish priorities and timing.")

    # Questions
    q_alloc = (f"How are you pacing {fund['vintage']} commitments given your current private equity position?"
               if known_status else
               f"Where does your private equity portfolio stand today against the {lp['pe_target']} target?")
    q_consultant = (f"Will {lp['consultant']} need to review {fund['name']} before your investment committee?"
                    if lp["consultant"] != NA else
                    "Do you work with an investment consultant, and will they review the fund before IC?")
    q_size = f"What commitment size and closing timeline would be realistic for {fund['name']}?"

    gaps = "\n".join(f"- {g}." for g in c["data_gaps"]) or "- None identified."

    return f"""### Snapshot
- **{lp['name']}** is a {lp['lp_type']} LP based in {location}, {aum}.
- {alloc}
- Key contacts: {people}; {consultant}.

### Relationship & history
- {history}
- {with_us}
- {pipeline}

### Fit for this fund
- {fund_line}
- {room}
- {strategy_fit}

### Talking points
- {tp_strategy}
- {tp_relationship}
- {tp_meeting}

### Questions to ask
- {q_alloc}
- {q_consultant}
- {q_size}

### Data gaps to fix
{gaps}
"""


# ---------- hallucination check ----------
#
# Every dollar amount and percentage in a brief must trace back to a figure in the context
# that was sent to the model. Figures are compared at the coarser of the two displayed
# precisions, so "$2B" matches a context "$1.9B" and "$1,897M" matches "$1.9B", but "$1.8B"
# does not. Percentage points ("+1.7 pts") count as percentages, since a brief may write
# a gap as "1.7%".

_MONEY_RE = re.compile(r"\$\s?(\d[\d,]*(?:\.\d+)?)\s*(billion|bn|b|million|mm|mn|m)?\b", re.I)
_PCT_RE = re.compile(r"(?<![\d.])(\d+(?:\.\d+)?)\s*(?:%|percent\b|per cent\b|pct\b"
                     r"|percentage points?\b|pts?\b)", re.I)
_BILLIONS = {"billion", "bn", "b"}


@dataclass(frozen=True)
class Figure:
    kind: str        # "money" (in $M) or "pct"
    value: Decimal
    precision: Decimal  # size of one unit in the last displayed digit, e.g. "$1.9B" -> 100 ($M)
    raw: str         # the text as written, for display


def _number(s: str) -> tuple[Decimal, Decimal]:
    s = s.replace(",", "")
    decimals = len(s.split(".")[1]) if "." in s else 0
    return Decimal(s), Decimal(1).scaleb(-decimals)


def extract_figures(text: str) -> list[Figure]:
    """All dollar amounts (normalized to $M) and percentages in a piece of text."""
    figs = []
    for m in _MONEY_RE.finditer(text):
        value, precision = _number(m.group(1))
        scale = 1000 if (m.group(2) or "").lower() in _BILLIONS else 1  # no unit = $M, the app's convention
        figs.append(Figure("money", value * scale, precision * scale, m.group(0).strip()))
    for m in _PCT_RE.finditer(text):
        value, precision = _number(m.group(1))
        figs.append(Figure("pct", value, precision, m.group(0).strip()))
    return figs


def _strings(obj):
    """Every string inside a nested dict/list context."""
    if isinstance(obj, dict):
        for v in obj.values():
            yield from _strings(v)
    elif isinstance(obj, (list, tuple)):
        for v in obj:
            yield from _strings(v)
    elif isinstance(obj, str):
        yield obj


def _same_after_rounding(a: Figure, b: Figure) -> bool:
    p = max(a.precision, b.precision)
    return ((a.value / p).to_integral_value(ROUND_HALF_UP)
            == (b.value / p).to_integral_value(ROUND_HALF_UP))


def verify_brief(text: str, context: dict) -> dict:
    """Check every $ amount and % in the brief against the figures in the context.

    Returns {"checked": int, "unverified": [figure text as written, ...]}.
    An empty "unverified" list means every figure traces back to the source data.
    """
    source = [f for s in _strings(context) for f in extract_figures(s)]
    found = extract_figures(text)
    unverified = []
    for f in found:
        if not any(f.kind == s.kind and _same_after_rounding(f, s) for s in source):
            if f.raw not in unverified:
                unverified.append(f.raw)
    return {"checked": len(found), "unverified": unverified}


# ---------- generation ----------

class BriefError(RuntimeError):
    """The AI response was unusable (cut off or missing sections)."""


def _validate(text: str, stop_reason: str | None) -> str:
    if stop_reason == "max_tokens":
        raise BriefError("the AI response was cut off before it finished")
    missing = [s for s in SECTIONS if f"### {s}" not in text]
    if missing:
        raise BriefError(f"the AI response was missing sections: {', '.join(missing)}")
    return text.strip() + "\n"


def generate_brief(context: dict, api_key: str | None = None, model: str = DEFAULT_MODEL) -> tuple[str, str]:
    """Return (markdown, source). Uses the Anthropic API if a key is available, else the template.

    Raises BriefError if the AI output is truncated or malformed, so callers can fall back.
    """
    api_key = api_key or os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        return template_brief(context), "template (no API key set)"
    import anthropic

    client = anthropic.Anthropic(api_key=api_key)
    msg = client.messages.create(
        model=model,
        max_tokens=MAX_OUTPUT_TOKENS,
        system=[{"type": "text", "text": SYSTEM_PROMPT, "cache_control": {"type": "ephemeral"}}],
        messages=[{"role": "user", "content": context_to_prompt(context)}],
    )
    text = _validate("".join(b.text for b in msg.content if b.type == "text"), msg.stop_reason)
    usage = f"{msg.usage.input_tokens} in / {msg.usage.output_tokens} out tokens"
    return text, f"{model} ({usage})"
