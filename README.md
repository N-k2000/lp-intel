# LP Intelligence & Pipeline Tracker

An internal tool for an Investor Relations team at a private investment firm. It brings LP research,
fundraising pipeline tracking, AI meeting prep and CRM data-quality checks into one app.

> **All data is synthetic.** Every LP, person, manager and fund is fictional ("Northbridge Partners" is a made-up firm).
> The DDQ answer library (firm-level and per-fund answers, including a fictional "Northbridge Structured Credit Fund I")
> uses invented people, service providers, track records and policies.
> The data loader is built so real sources (a CRM export, Preqin/Dakota extracts, public pension commitment reports) could replace it.

## What it does

| Page | What it answers | Who uses it |
|---|---|---|
| **Dashboard** | How close is each fund to its target, counting probability-weighted pipeline? | IR leadership |
| **LP Explorer** | Which LPs are under-allocated to private equity, how much room do they have, what have they committed before? Ranks prospects for each fund. | IR analysts, coverage officers |
| **Pipeline** | Editable pipeline by fund and coverage officer; changes save to the database. | Coverage officers |
| **Meeting Prep (AI)** | One-click, one-page brief before an LP meeting. Shows the tokens saved by sending only relevant context. | Coverage officers |
| **Data Quality** | Rule-based checks (missing/malformed emails, stale contacts, impossible percentages, duplicates, unowned pipeline) plus field completeness. | IR ops, CRM owners |
| **DDQ Assistant** | Pick a fund and paste a due-diligence question: finds the 3 most similar approved answers from that fund and the firm (with score, scope, owner and review date) and drafts a reply citing the answer IDs it used, or flags "Needs human answer". Warns "Review before sending" if a cited answer is over 12 months old. | IR, investor services, legal |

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
104 tests cover the allocation math, pipeline weighting, prospect scoring, data-quality rules, the brief builder,
AI output validation, the hallucination check on brief figures, DDQ migration, fund-scoped retrieval, the similarity
threshold, stale-answer warnings and citation checks, and smoke tests that render every page. Edge-case tests
(`tests/test_edge_cases.py`) cover blank, unicode, very long and injection-style questions, an empty answer library,
AI failures (network errors, cut-off, empty or malformed replies), date boundaries for staleness, and a brief for every
LP. Tests never call the real Anthropic API: a fixture in `tests/conftest.py` clears the key and blocks the client for
every test. GitHub Actions runs them on every push (`.github/workflows/tests.yml`).

## How it works

```
Dashboard.py, pages/        UI only (Streamlit). Reads tables, calls the library, renders.
lpintel/
  db.py                     SQLite schema + read/write helpers
  seed.py                   Synthetic data generator (with planted data-quality issues)
  analytics.py              Pure calculations: allocation room, fund progress, prospect scores
  quality.py                Data-quality rules, completeness, quality score
  briefs.py                 Context builder + prompt + LLM call (with template fallback)
  ddq.py                    DDQ retrieval (TF-IDF, fund-scoped), similarity gate, staleness, cited drafting
  ddq_library.py            ~100 fictional approved DDQ answers: firm-level + per fund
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
- **Retrieval before generation (DDQ).** Answers are drafted only from approved library text, scoped to one fund
  plus firm-level answers, with every sentence citing its source ID. See the DDQ Assistant section below.
- **Hallucination check.** Every dollar amount and percentage in a brief is checked against the data sent to the
  model (allowing for rounding). The page shows "All figures verified" or lists any figure that doesn't trace back.

### DDQ Assistant

**Library.** The `ddq_answers` table holds approved answers with `answer_id, scope, category, question, answer, owner,
last_reviewed`. `scope` is `Firm` (applies to every fund) or a `fund_id` from `funds`. The fictional library has
~20 firm-level answers (overview, ownership, compliance, cybersecurity, business continuity, valuation policy, ESG,
operations), ~10 per fund (strategy, team, track record, risk management, terms), and the original 42 answers for
"Northbridge Structured Credit Fund I" (fund 5, added as a closed fund so it doesn't appear on fundraising pages).
IDs are grouped by scope: `DDQ-001..042` structured credit, `DDQ-1xx` firm, `DDQ-2xx..5xx` funds 1-4.
Databases created by the earlier single-fund version are migrated automatically on connect (every row kept,
scoped to fund 5), then missing answers are added by ID without overwriting existing ones.

**Retrieval is fund-scoped.** You must pick a fund; `retrieve(question, fund_id)` filters to that fund's answers plus
firm-level answers *before* ranking, so another fund's answer can never be returned, however similar its wording.
Many DDQ questions are identical across funds ("What are the management fee and carried interest terms?"), which is
exactly where mixing funds would be dangerous. A drafted citation to an answer that wasn't retrieved, including
another fund's, is rejected.

**Safeguards.**
- *Needs human answer:* if the best similarity is below 0.17, no draft is written and the API isn't called. The
  model can also reply that none of the matches apply (keyword overlap such as "business travel" vs "business
  continuity" can pass the threshold).
- *Review before sending:* if any **cited** answer was last reviewed more than 12 months ago (or has no review date),
  the draft shows a warning listing those answers and their owners. Retrieved-but-uncited answers don't trigger it.
- Every match shows its similarity score, scope (Firm or fund name), owner and last-reviewed date.

**Similarity.** Mean of cosine similarities from word (1-2 gram) and character (3-5 gram) TF-IDF, after expanding DDQ
shorthand (OC, IC, FX, LP, NAV, AUM, carry, BCP, KYC, AML, key man). The vectorizers are fitted on the whole library so
scores are comparable across funds. The 0.17 threshold was calibrated on paraphrased in-scope questions and
out-of-scope ones; it is a first filter, not a guarantee.

**Limitations.** TF-IDF matches words, not meaning: a question phrased very differently from the library (e.g.
"Who leads the fund?") can fall below the threshold, and a word shared with an unrelated answer can lift a score
("favorite restaurant in London" scores just under 0.17 against the firm's offices answer). Questions worded
identically across funds score lower than unique ones because TF-IDF down-weights common wording. Embeddings would
be the next step. Review dates are synthetic and relative to 10 Dec 2026, so more answers turn stale as time passes.

### Key formulas
- `gap_pct = PE target % - PE actual %`
- `room_musd = max(gap_pct, 0) / 100 x AUM`
- Weighted pipeline = sum of `expected size x probability` over open stages (Prospect, Intro Meeting, Due Diligence, Soft Circle)
- Prospect score (0-100) = room 40 + strategy history 30 + existing relationship 20 + ticket >= $25M 10
- DDQ similarity = mean(word TF-IDF cosine, character TF-IDF cosine) over the selected fund + firm answers;
  below 0.17 = "Needs human answer"; cited answer last reviewed > 12 months ago = "Review before sending"

## Ideas for next steps
- Salesforce / Snowflake connector in place of SQLite; nightly sync with data-lineage logging
- Sign-in and per-user views; audit trail on pipeline edits
- Scheduled weekly "data completeness" email to record owners
- React or Next.js front end over a FastAPI service if the tool outgrows Streamlit

Built with Claude Code.
