# LP Intelligence & Pipeline Tracker

An internal tool for an Investor Relations team at a private investment firm. It brings LP research,
fundraising pipeline tracking, AI meeting prep and CRM data-quality checks into one app.

> **All data is synthetic.** Every LP, person, manager and fund is fictional ("Northbridge Partners" is a made-up firm).
> The data loader is built so real sources (a CRM export, Preqin/Dakota extracts, public pension commitment reports) could replace it.

## What it does

| Page | What it answers | Who uses it |
|---|---|---|
| **Dashboard** | How close is each fund to its target, counting probability-weighted pipeline? | IR leadership |
| **LP Explorer** | Which LPs are under-allocated to private equity, how much room do they have, what have they committed before? Ranks prospects for each fund. | IR analysts, coverage officers |
| **Pipeline** | Editable pipeline by fund and coverage officer; changes save to the database. | Coverage officers |
| **Meeting Prep (AI)** | One-click, one-page brief before an LP meeting. Shows the tokens saved by sending only relevant context. | Coverage officers |
| **Data Quality** | Rule-based checks (missing/malformed emails, stale contacts, impossible percentages, duplicates, unowned pipeline) plus field completeness. | IR ops, CRM owners |

## Run it locally

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run Dashboard.py         # opens http://localhost:8501
```

The database (`data/lpintel.db`) is created and filled with synthetic data on first run.
To reset it: `python -m lpintel.seed`.

**Optional: use a real LLM for briefs.** Without a key the app writes briefs from a template, so it always works.
```bash
export ANTHROPIC_API_KEY=sk-ant-...     # Windows PowerShell: $env:ANTHROPIC_API_KEY="sk-ant-..."
```
On Streamlit Community Cloud, put the key in the app's **Secrets** as `ANTHROPIC_API_KEY = "..."`. Never commit it.

## Tests

```bash
pytest -q
```
18 tests cover the allocation math, pipeline weighting, prospect scoring, data-quality rules, the brief builder,
AI output validation, the hallucination check on brief figures, and a smoke test that renders every page. GitHub Actions runs them on every push (`.github/workflows/tests.yml`).

## How it works

```
Dashboard.py, pages/        UI only (Streamlit). Reads tables, calls the library, renders.
lpintel/
  db.py                     SQLite schema + read/write helpers
  seed.py                   Synthetic data generator (with planted data-quality issues)
  analytics.py              Pure calculations: allocation room, fund progress, prospect scores
  quality.py                Data-quality rules, completeness, quality score
  briefs.py                 Context builder + prompt + LLM call (with template fallback)
tests/                      pytest suite
```

Design choices:
- **Logic separated from UI.** Every calculation lives in `lpintel/` as a plain function, so it can be tested
  and reused (for example by a scheduled report) without the web app.
- **Never guess on bad data.** If AUM or an allocation figure is missing or impossible, the room calculation returns
  *Unknown* and the record shows up on the Data Quality page, rather than producing a misleading number.
- **Transparent scoring.** The prospect score is additive and every component is shown, so a coverage officer can
  see *why* an LP ranks where it does.
- **Token-efficient AI.** The brief sends one LP's compact context (~500 tokens) instead of the whole CRM (~9,000),
  a fixed system prompt that can be cached, and a capped output length. The exact prompt is visible in the app.
- **Hallucination check.** Every dollar amount and percentage in a brief is checked against the data sent to the
  model (allowing for rounding). The page shows "All figures verified" or lists any figure that doesn't trace back.

### Key formulas
- `gap_pct = PE target % - PE actual %`
- `room_musd = max(gap_pct, 0) / 100 x AUM`
- Weighted pipeline = sum of `expected size x probability` over open stages (Prospect, Intro Meeting, Due Diligence, Soft Circle)
- Prospect score (0-100) = room 40 + strategy history 30 + existing relationship 20 + ticket >= $25M 10

## Ideas for next steps
- Salesforce / Snowflake connector in place of SQLite; nightly sync with data-lineage logging
- Sign-in and per-user views; audit trail on pipeline edits
- Scheduled weekly "data completeness" email to record owners
- React or Next.js front end over a FastAPI service if the tool outgrows Streamlit

Built with Claude Code.
