# LP Intelligence & Pipeline Tracker

**An internal tool for a private equity firm's Investor Relations team.** It brings LP research, fundraising
pipeline tracking, AI meeting prep, DDQ answer drafting and CRM data-quality checks into one app.

### ▶ Live app: **[example-lp-dashboard.streamlit.app](https://example-lp-dashboard.streamlit.app/)**

[![tests](https://github.com/N-k2000/lp-intel/actions/workflows/tests.yml/badge.svg)](https://github.com/N-k2000/lp-intel/actions/workflows/tests.yml)
&nbsp;Python · pandas · Streamlit · SQLite · scikit-learn · Anthropic Claude API · 104 pytest tests

> **All data is synthetic.** "Northbridge Partners" and every LP, person, fund, track record and DDQ answer are
> fictional. The data loader is built so real sources (a CRM export, Preqin/PitchBook extracts, public pension
> commitment reports) could replace it.

---

## The problem

An IR team raising a fund works from a CRM, spreadsheets, third-party LP databases and email. The same
questions come up every week:

- *How close is each fund to its target, realistically?*
- *Which LPs have room to commit more to private equity, and which have backed this strategy before?*
- *What do I need to know before tomorrow's meeting with this pension?*
- *How did we answer this DDQ question last time, for this fund?*
- *Can we trust the CRM data behind all of this?*

This app answers each one on its own page.

---

## A 3-minute tour of the live app

| Step | Page | What to try | What it shows |
|---|---|---|---|
| 1 | **Dashboard** | Look at the progress bars | Each fund's progress to target, counting probability-weighted pipeline |
| 2 | **LP Explorer → Prospect ranking** | Pick a fund | LPs not yet in that fund's pipeline, ranked by a transparent 0–100 score |
| 3 | **Meeting Prep** | Pick any LP and click *Generate brief* | A one-page brief, with every figure checked against the source data |
| 4 | **DDQ Assistant** | Ask *"What are the management fee and carried interest terms?"*, then switch funds | Drafts that cite approved answers and only use the chosen fund's answers |
| 5 | **DDQ Assistant** | Ask *"What is your parental leave policy?"* | Flags "Needs human answer" instead of guessing |
| 6 | **Data Quality** | Filter to High severity | Deliberately planted CRM errors, caught by rule-based checks |

---

## Pages

### 1. Dashboard: *how close is each fund to target?*
Headline figures (LPs tracked, open pipeline, committed capital, data-quality score), a progress bar per fund
and pipeline totals by stage. Progress counts committed capital plus **probability-weighted pipeline**, because
a $200M prospect at 10% probability is not $200M.

### 2. LP Explorer: *who has room to commit, and who fits this fund?*
- **All LPs:** a filterable table of AUM, PE target vs actual allocation, the gap, and **dollar room under
  target**. It can be exported to CSV.
- **LP profile:** a single LP's commitment history, contacts and meeting notes.
- **Prospect ranking:** scores LPs not yet in a fund's pipeline on room (40), prior commitments to the strategy
  (30), existing relationship with the firm (20) and ticket size (10). Each component is shown, so a coverage
  officer can see *why* an LP ranks where it does.

### 3. Pipeline: *where is every LP in the process?*
An editable grid filtered by fund and coverage officer. Stage, expected size, probability and next step can be
changed, and only the changed rows are saved to the database.

### 4. Meeting Prep (AI): *what do I need to know before this meeting?*
A one-click, six-section brief: Snapshot, Relationship & history, Fit for this fund, Talking points, Questions to
ask, Data gaps to fix.
- **Token-efficient:** it sends one LP's compact context (~600 tokens) instead of the whole CRM (~8,900),
  about 93% less. The page shows both numbers, and the exact prompt can be inspected.
- **Figure check:** every $ amount and % in the brief is checked against the source data, allowing for rounding.
  The page shows either *All figures verified* or a list of figures that don't match.
- **Always works:** with no API key, or if the AI reply is cut off or malformed, it falls back to a
  deterministic template brief.
- Meetings logged on the page appear in the next brief.

### 5. Data Quality: *can we trust the data?*
Rule-based checks, grouped by severity:

| Severity | Examples |
|---|---|
| High | missing or malformed emails, missing AUM, impossible percentages, open pipeline with no size |
| Medium | contacts unverified for 12+ months, duplicates, LPs with no contacts, unowned pipeline, late-stage deals untouched for 60+ days |
| Low | missing titles, LP profiles not refreshed for 6+ months |

The page also shows field-completeness bars, an overall 0–100 score and a CSV export of issues. A missing
consultant is reported as completeness, not as an error, because many LPs don't use one.

### 6. DDQ Assistant: *how did we answer this before, for this fund?*
Pick a fund and paste a due-diligence question. The assistant finds the 3 most similar answers in a library of
102 approved answers and shows each one's similarity score, scope, owner and review date. It then drafts a
reply in which **every sentence cites an approved answer ID**.
- **Fund-scoped:** it searches only that fund's answers plus firm-level answers. Fee and carry questions are
  worded the same for every fund, so this stops another fund's terms from being returned. A citation to an
  answer that wasn't retrieved is rejected.
- **Needs human answer:** if the best match scores below 0.17, no draft is written and no AI call is made.
- **Review before sending:** a warning appears if a cited answer hasn't been reviewed in 12+ months.

---

## How the AI is kept honest

In finance, a wrong number in front of an LP is worse than no number. The safeguards are:

1. **Retrieval before generation.** The model sees only the relevant facts: one LP, or the top approved answers
   for one fund.
2. **Pre-formatted figures.** Numbers arrive already formatted ("$1.9B", "+1.7 pts"), and the model is told not
   to do its own arithmetic.
3. **Constrained output.** Fixed sections, a word limit and required citations.
4. **Checking after generation.** Every figure is verified, citations are checked against what was retrieved,
   and the structure is validated.
5. **Fallbacks.** A deterministic template if the AI is unavailable or its output is unusable, and an explicit
   "needs a human" path for questions the library doesn't cover.

---

## Key formulas

| Measure | Formula |
|---|---|
| Allocation gap | `PE target % − PE actual %` |
| Room under target | `max(gap, 0) / 100 × AUM`; left blank if any input is missing or impossible |
| Weighted pipeline | `Σ expected size × probability` over Prospect, Intro Meeting, Due Diligence and Soft Circle |
| % to target | `(committed + weighted pipeline) / fund target` |
| Prospect score (0–100) | `room/max room × 40 + strategy history 30 + relationship 20 + ticket ≥ $25M 10` |
| Data-quality score | `100 − 100 × (3·High + 1.5·Medium + 0.5·Low) / (3 × records checked)` |
| DDQ similarity | mean of word (1–2 gram) and character (3–5 gram) TF-IDF cosine similarity; below 0.17 = needs a human |

---

## Architecture

```
Dashboard.py, pages/   UI only (Streamlit): reads data, calls the library, renders
lpintel/
  db.py                SQLite schema and read/write helpers
  seed.py              synthetic data generator (with planted data-quality issues)
  analytics.py         pure calculations: allocation room, fund progress, prospect scores
  quality.py           data-quality rules, completeness, score
  briefs.py            brief context builder, prompt, LLM call, figure check, template fallback
  ddq.py               fund-scoped TF-IDF retrieval, similarity threshold, staleness, cited drafting
  ddq_library.py       ~100 fictional approved DDQ answers (firm-level and per fund)
tests/                 pytest suite, run by GitHub Actions on every push
```

**Design choices**
- **Logic separated from UI.** Every calculation is a plain, tested function, so it could be reused by a
  scheduled report or another front end.
- **Never guess on bad data.** Missing or impossible inputs give *Unknown* and appear on the Data Quality page,
  instead of producing a misleading number.
- **Transparent over clever.** An additive prospect score and visible similarity scores, so users can trust the
  output and argue with it.

## Testing

**104 tests** cover the allocation maths, pipeline weighting, prospect scoring, data-quality rules, the
brief builder and figure check, AI output validation, DDQ fund scoping, the similarity threshold, staleness and
citation checks, plus smoke tests that render every page. Edge cases include blank, unicode, very long and
prompt-injection-style questions, an empty answer library, AI failures (network errors, truncated, empty or
malformed replies) and date boundaries. Tests never call the real API.

```bash
pytest -q
```

## Run locally

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run Dashboard.py         # http://localhost:8501
```

The SQLite database is created and filled with synthetic data on first run (reset with `python -m lpintel.seed`).
To use the Claude API for briefs and DDQ drafts, set `ANTHROPIC_API_KEY`. Without it, the app uses its template
fallbacks.

## Limitations and next steps

- **DDQ search matches words, not meaning.** A very differently worded question can fall below the threshold.
  Embeddings are the next step, keeping the same fund scoping and safeguards.
- **The prospect score weights are a reasoned starting point**, not fitted to outcomes. With real data, I'd
  backtest them against which LPs actually committed.
- **Production path:** a Salesforce/DealCloud or Snowflake connector instead of SQLite, sign-in and an audit
  trail on pipeline edits, a weekly data-completeness email to record owners, and FastAPI + React if the tool
  outgrows Streamlit.

---

Built with Claude Code.
