"""Data-quality rules for the CRM-style tables.

Each rule returns rows of: severity, table, record_id, record, field, issue.
Add a new rule by writing a function and listing it in RULES.
"""

import re
from datetime import date

import pandas as pd

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[a-z]{2,}$", re.I)
STALE_CONTACT_DAYS = 365
STALE_LP_DAYS = 180


def _blank(v) -> bool:
    return v is None or (isinstance(v, float) and pd.isna(v)) or (isinstance(v, str) and not v.strip())


def _days_since(iso: str | None, today: date) -> float | None:
    if _blank(iso):
        return None
    return (today - date.fromisoformat(iso)).days


def check_contacts(t: dict, today: date) -> list[dict]:
    out = []
    lp_names = t["lps"].set_index("lp_id")["name"]
    for r in t["contacts"].itertuples():
        rec = f"{r.name} ({lp_names.get(r.lp_id, '?')})"
        if _blank(r.email):
            out.append(dict(severity="High", table="contacts", record_id=r.contact_id, record=rec,
                            field="email", issue="Missing email"))
        elif not EMAIL_RE.match(r.email):
            out.append(dict(severity="High", table="contacts", record_id=r.contact_id, record=rec,
                            field="email", issue=f"Malformed email: '{r.email}'"))
        if _blank(r.title):
            out.append(dict(severity="Low", table="contacts", record_id=r.contact_id, record=rec,
                            field="title", issue="Missing title"))
        age = _days_since(r.last_verified, today)
        if age is not None and age > STALE_CONTACT_DAYS:
            out.append(dict(severity="Medium", table="contacts", record_id=r.contact_id, record=rec,
                            field="last_verified", issue=f"Not verified in {int(age)} days"))

    dupes = t["contacts"][t["contacts"].duplicated(subset=["lp_id", "name", "email"], keep="first")]
    for r in dupes.itertuples():
        out.append(dict(severity="Medium", table="contacts", record_id=r.contact_id,
                        record=f"{r.name} ({lp_names.get(r.lp_id, '?')})", field="(row)",
                        issue="Duplicate contact (same LP, name and email)"))
    return out


def check_lps(t: dict, today: date) -> list[dict]:
    out = []
    for r in t["lps"].itertuples():
        for field in ("aum_musd", "pe_target_pct", "pe_actual_pct"):
            val = getattr(r, field)
            if pd.isna(val):
                out.append(dict(severity="High", table="lps", record_id=r.lp_id, record=r.name,
                                field=field, issue="Missing value (breaks allocation analysis)"))
            elif field.endswith("_pct") and not 0 <= val <= 100:
                out.append(dict(severity="High", table="lps", record_id=r.lp_id, record=r.name,
                                field=field, issue=f"Impossible percentage: {val}"))
        age = _days_since(r.last_updated, today)
        if age is not None and age > STALE_LP_DAYS:
            out.append(dict(severity="Low", table="lps", record_id=r.lp_id, record=r.name,
                            field="last_updated", issue=f"Profile not refreshed in {int(age)} days"))
        if not (t["contacts"]["lp_id"] == r.lp_id).any():
            out.append(dict(severity="Medium", table="lps", record_id=r.lp_id, record=r.name,
                            field="(contacts)", issue="LP has no contacts"))
    return out


def check_pipeline(t: dict, today: date) -> list[dict]:
    out = []
    lp_names = t["lps"].set_index("lp_id")["name"]
    fund_names = t["funds"].set_index("fund_id")["name"]
    for r in t["pipeline"].itertuples():
        rec = f"{lp_names.get(r.lp_id, '?')} / {fund_names.get(r.fund_id, '?')}"
        if pd.isna(r.expected_musd) and r.stage != "Declined":
            out.append(dict(severity="High", table="pipeline", record_id=r.pipeline_id, record=rec,
                            field="expected_musd", issue="Open pipeline row has no expected size"))
        if _blank(r.owner):
            out.append(dict(severity="Medium", table="pipeline", record_id=r.pipeline_id, record=rec,
                            field="owner", issue="No coverage officer assigned"))
        age = _days_since(r.updated, today)
        if r.stage in ("Due Diligence", "Soft Circle") and age is not None and age > 60:
            out.append(dict(severity="Medium", table="pipeline", record_id=r.pipeline_id, record=rec,
                            field="updated", issue=f"Late-stage row untouched for {int(age)} days"))
    return out


RULES = [check_lps, check_contacts, check_pipeline]
SEVERITY_ORDER = {"High": 0, "Medium": 1, "Low": 2}


def run_checks(tables: dict, today: date | None = None) -> pd.DataFrame:
    today = today or date.today()
    rows = [issue for rule in RULES for issue in rule(tables, today)]
    df = pd.DataFrame(rows, columns=["severity", "table", "record_id", "record", "field", "issue"])
    return df.sort_values("severity", key=lambda s: s.map(SEVERITY_ORDER)).reset_index(drop=True)


def completeness(df: pd.DataFrame, fields: list[str]) -> pd.DataFrame:
    """% of rows with a non-empty value, per field."""
    pct = [(f, round(100 * (df[f].notna() & (df[f].astype(str).str.strip() != "")).mean(), 1))
           for f in fields]
    return pd.DataFrame(pct, columns=["field", "pct_complete"])


def quality_score(tables: dict, issues: pd.DataFrame) -> float:
    """Simple 0-100 score: start at 100, subtract weighted issues per record checked."""
    n_records = len(tables["lps"]) + len(tables["contacts"]) + len(tables["pipeline"])
    weights = {"High": 3, "Medium": 1.5, "Low": 0.5}
    penalty = issues["severity"].map(weights).sum() if not issues.empty else 0
    return round(max(0.0, 100 - 100 * penalty / max(1, n_records * 3)), 1)
