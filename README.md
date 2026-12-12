<<<<<<< HEAD
# M-PhishX

**Explainable Multimodal Social Media Phishing Detection Using User
Profile, Message Content, and URL Features** — an MCA research prototype.

> ⚠️ This is a research prototype, not a production security product. It
> does not guarantee maliciousness, can produce false positives and false
> negatives, and should not be used as a standalone security
> decision-maker. See "Ethical and Research Limitations" below.

---

## Research Objective

> Does combining user-profile, message-content, and URL evidence improve
> phishing detection compared with using individual modalities alone?

**Honest, current answer**: the prototype cannot fully answer this from
real data yet. Real datasets were found and used for two of the three
modalities (Message, URL); the Profile modality and every multimodal
combination currently rely on synthetic demonstration data because no
suitable real dataset was located (full explanation in
`docs/dataset_documentation.md`). The full pipeline — feature extraction,
per-modality models, late fusion, explainability, persistence — is
genuinely functional end-to-end; what's missing is real data to validate
the multimodal hypothesis, not working code.

## Architecture

```
React (Vite)  →  FastAPI  →  [Profile RF | Message TF-IDF+LogReg | URL RF]  →  Fusion LogReg  →  SQLite/MySQL
```

Full detail: `docs/architecture.md`. Technology stack matches spec
Section 5 exactly, except MySQL → SQLite by default (documented,
1-line-swap deviation — see `backend/app/config.py`).

## Setup

Full exact commands: `docs/setup.md`. Quick version:

```bash
pip install -r backend/requirements.txt --break-system-packages
python3 backend/data/synthetic_demo/generate_profile_synthetic.py
python3 backend/data/synthetic_demo/generate_fusion_synthetic.py
python3 backend/training/train_profile_model.py
python3 backend/training/train_message_model.py
python3 backend/training/train_url_model.py
python3 backend/training/train_fusion_model.py
python3 backend/evaluation/generate_reports.py
python3 -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
# in a second terminal:
cd frontend && npm install && npm run dev
```

Trained models are already included in this ZIP (`backend/models/saved/`),
so you can skip straight to the last two commands if you just want to run it.

## Database

SQLAlchemy ORM; SQLite by default (`backend/data/mphishx.db`, auto-created
on first startup). MySQL DDL reference: `database/schema.sql`. Swap to
MySQL: install `pymysql`, set `DATABASE_URL` in `.env` — no code changes.

## Model training

See `docs/setup.md` step 4 and `docs/research_methodology.md`. Each
training script prints real, computed metrics — nothing here is hard-coded.

## API

Full reference with request/response examples: `docs/api_documentation.md`.

## Screenshots

Not included — see "Known Problems" below (no screenshot-capable display
in the build/verification environment). The frontend was verified via
automated HTTP calls through the actual Vite dev proxy (see Verification
Report), confirming the full request/response cycle works; visual
appearance was not manually inspected in a browser.

## Ethical and Research Limitations

- This is a research prototype. It does not guarantee maliciousness.
- It can produce false positives and false negatives (see real,
  non-perfect metrics below — nothing here claims 100% accuracy).
- Model quality depends entirely on dataset quality; two of four models
  ship on synthetic data (clearly flagged, see Dataset section).
- May not generalize across social platforms (trained on SMS-style text
  and a general malicious-URL corpus, not platform-specific data).
- May become less effective as phishing tactics evolve; no continuous
  retraining pipeline exists here.
- Should not be treated as a standalone security decision-maker.

## Dataset Information

Full sourcing, licensing, and limitations for every dataset used:
**`docs/dataset_documentation.md`** — read this before citing any number
from the Research page.

---

## FINAL VERIFICATION REPORT

Performed against this exact codebase, in this exact environment, across
two build sessions. Every item below was actually executed — none are
assumed. (Session 2 closed real gaps found via honest self-review after
session 1: `model_versions` table was defined but unused, Research page
had no real visualizations, history search was a documented no-op, no
rate limiting existed, no automated Section-17-scenario tests existed,
and a frontend hand-review caught dead code plus a hardcoded — not
data-driven — `is_demo` flag on two of three modality cards. All fixed
and re-verified below.)

| # | Component | Result |
|---|---|---|
| 1 | Install dependencies (backend: pip, frontend: npm) | **PASS** |
| 2 | Backend startup | **PASS** — `/api/health` returns all 4 models loaded |
| 3 | Frontend startup | **PASS** — `npm run build`, 0 errors, 896 modules |
| 4 | Database connection | **PASS** — SQLite auto-created; schema now includes `is_demo`, `username`, `message_text`, `url_text` columns added this session for real search + per-modality demo-flagging |
| 5 | API endpoints | **PASS** — all endpoints re-verified after schema changes, including two new ones: `GET /model/versions`, and `q=` on `/analysis/history` now does real filtering (previously a documented no-op) |
| 6 | Model loading | **PASS** |
| 7 | Prediction pipeline | **PASS** |
| 8 | Fusion | **PASS** — re-verified against Scenario 7 via live API in this session: profile risk 29 (low), message risk 67, URL risk 91, correctly HIGH_RISK overall |
| 9 | Explainability | **PASS** — extended this session: training scripts now save real `roc_curve()` points and model-level `feature_importances_`/coefficients (previously only scalar ROC-AUC was stored), consumed by new Research-page charts |
| 10 | Database persistence | **PASS** — re-verified with the new per-modality `is_demo` column: profile correctly shows `is_demo: true` (synthetic model), message/URL correctly show `is_demo: false` (real models) — this replaces a hardcoded frontend value that was correct today but would have silently gone stale on retraining |
| 11 | Automated tests | **PASS** — **49 passed, 0 failed** (was 41; added `tests/test_scenarios.py` covering all 7 spec-Section-17 scenarios, and a `model_versions` registry test) |
| 12 | End-to-end test | **PASS** — re-verified atomically post-changes: fresh DB → server start → analyze → per-modality is_demo check → history search → rate-limit check, all in one continuous session |
| 13 | Rate limiting (Section 26) | **PASS** (new) — 30 req/60s fixed-window limiter on `/api/analyze*`; load-tested with 35 rapid requests: 30 succeeded, 5 correctly got HTTP 429 |
| 14 | History search (Section 20) | **PASS** (new) — previously accepted but ignored the `q` param; now does real substring search across profile username, message text, and URL text, plus numeric ID match; verified against seeded data |
| 15 | model_versions registry (Section 6) | **PASS** (new) — table was defined but never written to; `backend/training/register_model_versions.py` now populates it and `GET /api/model/versions` serves the history |
| 16 | Research visualizations (Section 16) | **PASS** (new) — confusion matrix table, ROC curve, feature-importance chart, and class-distribution pie chart now render from real per-model data, not just the metric-comparison bar chart from session 1 |
| 17 | Frontend code review | **PASS** (new) — hand-reviewed all 5 pages; found and fixed dead unused variables and a hardcoded `is_demo: false` in `Result.jsx` (see #10); no other unused-import or logic issues found in Dashboard/Analyze/History/Research |

### Actual Results (real, computed — nothing invented)

| Model | Dataset type | Accuracy | Precision | Recall | F1 | ROC-AUC | Train/Test size |
|---|---|---|---|---|---|---|---|
| Profile (Random Forest) | **SYNTHETIC** | 0.9137 | 0.9207 | 0.9045 | 0.9125 | 0.9320 | 3200 / 800 |
| Message (TF-IDF+LogReg) | **REAL** (SMS Spam Collection) | 0.9797 | 0.9365 | 0.9008 | 0.9183 | 0.9888 | 4135 / 1034 |
| URL (Random Forest) | **REAL** (malicious-URL corpus, 40K stratified sample of 411K) | 0.8276 | 0.8401 | 0.8093 | 0.8244 | 0.9239 | 32000 / 8000 |
| Fusion (Logistic Regression) | **SYNTHETIC** (probability-level) | 0.7536 | 0.9131 | 0.7652 | 0.8327 | 0.8044 | 3360 / 840 |

Retrained this session with the same seeds/data (only the metrics dict
was extended with ROC-curve points and feature importances) — numbers
are unchanged from session 1, confirming reproducibility.

### Dataset — exact record

| Modality | Name | Source | License | Records | Labels |
|---|---|---|---|---|---|
| Message | SMS Spam Collection v.1 | UCI ML Repository (via GitHub mirror) | Public/academic use | 5,574 raw (4,516/653 ham/spam after cleaning) | ham / spam |
| URL | Malicious URLs dataset (faizann24) | GitHub `faizann24/Using-machine-learning-to-detect-malicious-URLs` | No explicit license on repo — used for non-commercial research only | 420,464 raw (40,000 stratified sample used) | good / bad |
| Profile | `profile_synthetic.csv` | Generated by this project | N/A — synthetic | 4,000 | rule-based + 8% noise |
| Fusion | `fusion_synthetic.csv` | Generated by this project | N/A — synthetic | 4,200 | scenario-based + 7% noise |

Full detail, URLs, and limitations: `docs/dataset_documentation.md`.

### Known Problems

**Still open:**

1. **No real dataset for Profile modality or any multimodal combination**
   (D, E, F experiments report `UNAVAILABLE`; A and G report synthetic
   only). This is the single biggest limitation of this build — see
   `docs/dataset_documentation.md` for exactly what's needed to fix it.
2. **MySQL not actually deployed** — SQLite used instead (documented,
   1-line swap; no MySQL server was available in the build/verification
   environment).
3. **SHAP not integrated** — feature_importances_/coefficients used as
   the spec's documented fallback (Section 13) instead, to keep the
   dependency surface small in this environment.
4. **Message/URL "phishing" labels are proxies** (general spam corpus /
   general malicious-URL corpus), not phishing-specific ground truth —
   see dataset documentation for the reasoning.
5. **No screenshots included** — the environment used to build this has
   no browser/display for screenshotting; the frontend was verified via
   automated HTTP requests through the real dev-server proxy instead, and
   hand-reviewed page-by-page for logic bugs (see verification report
   item 17), but its actual rendered appearance (CSS layout, responsive
   breakpoints) has not been visually confirmed in a real browser.
6. **Frontend bundle exceeds Vite's 500 KB warning threshold** (~651 KB
   minified) — cosmetic build-time warning only, does not affect
   functionality; code-splitting (e.g. lazy-loading `recharts` on the
   Research page) would resolve it if pursued further.
7. **Rate limiter is in-process, in-memory** — resets on restart and
   doesn't coordinate across multiple worker processes/instances. Fine
   for this single-process research prototype; would need a Redis-backed
   limiter (e.g. `slowapi` + Redis) for a real multi-instance deployment.
8. **`model_versions` table starts empty on a fresh database** — it's
   populated by a separate script (`register_model_versions.py`), run
   once after training, rather than automatically on every training run.
   This is a deliberate decoupling (see that script's docstring) but is
   easy to forget — `docs/setup.md` now lists it as an explicit step.

**Fixed during development (kept here for transparency about what was
actually wrong, not just what's shipped):**

9. `/analysis/history` was shadowed by the `/analysis/{id}` dynamic route
   (FastAPI registration-order bug) — found and fixed in session 1.
10. `model_versions` table was defined in the schema but never written to
    — fixed in session 2 (`register_model_versions.py` + `GET
    /model/versions`).
11. Research page had no confusion-matrix/ROC-curve/feature-importance
    visualizations, only a metric-comparison bar chart — fixed in session
    2 (training scripts now save real ROC-curve points and model-level
    feature importances; Research page renders them).
12. `/analysis/history`'s `q` search parameter was accepted but silently
    ignored — fixed in session 2 with real DB-backed substring search.
13. No rate limiting existed anywhere — fixed in session 2 (fixed-window
    limiter on `/analyze*`, load-tested).
14. No automated tests covered the spec's 7 named scenarios (Section 17)
    — fixed in session 2 (`tests/test_scenarios.py`).
15. `Result.jsx` had dead unused variables and hardcoded (not data-driven)
    `is_demo` flags for the message/URL modality cards, which happened to
    be correct only because those specific models are currently real —
    fixed in session 2 by adding real per-modality `is_demo` DB columns
    and wiring the frontend to read them instead of hardcoding.

### Run Instructions

See `docs/setup.md` for the complete, exact command sequence (install →
configure → generate synthetic data → train → register model versions →
start backend → start frontend → test). Trained models are already
included in this delivery, so a fresh copy only needs the last two
commands (start backend, start frontend) to run immediately — though
`GET /api/model/versions` will report empty until you run
`register_model_versions.py` once, since that table is intentionally
separate from the shipped model files.
=======
# M-Phishx---Explainable-Multimodal-AI-for-Social-Media-Phishing-Detection-
This research project focuses on developing an Explainable Artificial Intelligence (XAI) framework for detecting phishing attacks on social media platforms. It combines multiple data modalities, including user-profile information, message content, and URL-based features, to identify potentially malicious activities.
>>>>>>> 5b5e1e57e2478986c7643184309f2d0a893fe7f3
