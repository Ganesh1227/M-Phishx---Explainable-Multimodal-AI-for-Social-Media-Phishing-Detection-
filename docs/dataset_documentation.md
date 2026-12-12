# Dataset Documentation

This document is the canonical record of every dataset used in M-PhishX,
per spec Section 4 and Section 30. **Read this before citing any number
from the Research page.**

## Summary table

| Modality | Dataset | Real or Synthetic | Used as research evidence? |
|---|---|---|---|
| Message | SMS Spam Collection v.1 | **Real** | Yes (proxy, see limitations) |
| URL | Malicious URLs dataset (faizann24) | **Real** | Yes (proxy, see limitations) |
| Profile | `profile_synthetic.csv` (generated) | **Synthetic** | No — demo/integration only |
| Fusion (multimodal) | `fusion_synthetic.csv` (generated) | **Synthetic** | No — demo/integration only |

No dataset in this project pairs profile + message + URL evidence from
the same real social-media event. **We did not fabricate such a pairing.**
Sections below explain why, and what would be needed to fix this.

---

## 1. Message modality — SMS Spam Collection v.1

- **Source**: Almeida, T.A., Gómez Hidalgo, J.M., Yamakami, A. "Contributions
  to the Study of SMS Spam Filtering: New Collection and Results."
  Proceedings of the 2011 ACM Symposium on Document Engineering (DOCENG'11).
  Donated to the UCI Machine Learning Repository, 2012-06-21.
- **Mirror actually downloaded**:
  `https://raw.githubusercontent.com/mohitgupta-1O1/Kaggle-SMS-Spam-Collection-Dataset-/master/spam.csv`
- **License**: Publicly available for academic/research use (UCI ML
  Repository terms); this specific GitHub mirror redistributes the same
  public dataset.
- **Local copy**: `backend/data/raw/sms_spam_raw.csv`
- **Version/date**: Collection finalized 2012; downloaded into this
  project on the build date recorded in `backend/models/saved/message_model_meta.json`.
- **Records**: 5,574 raw rows; after de-duplication (Section 24 leakage
  prevention), fewer unique rows are used for training (see
  `message_model_meta.json` -> `metrics.train_size` + `test_size`).
- **Fields**: `v1` (label: ham/spam), `v2` (raw SMS text).
- **Labels**: binary — `ham` (legitimate) / `spam` (mapped to phishing
  class = 1 in this project).
- **Preprocessing**: normalization (whitespace collapse), URL token
  substitution, duplicate removal, TF-IDF (1-2 grams, max 5000 features,
  min_df=2) fit only on the training split.
- **Limitation**: this is a **general SMS spam corpus**, not a
  phishing-specific corpus. A meaningful fraction of "spam" messages are
  advertising rather than social-engineering/credential-theft attempts,
  and some real phishing messages (e.g. spear-phishing, sent via
  platforms other than SMS) look nothing like this corpus's spam. It is
  used because (a) it is real and verifiably sourced, (b) it captures
  urgency/financial/credential-request language patterns that overlap
  meaningfully with phishing messages, and (c) no larger, better-labeled,
  freely-redistributable phishing-message corpus was located during this
  build. Treat message-modality metrics as an estimate of the model's
  ability to detect *scam-style manipulative language* generally, not a
  phishing-specific benchmark.

## 2. URL modality — Malicious URLs dataset (faizann24)

- **Source**: Faizan Ahmad, "Using Machine Learning to Detect Malicious
  URLs", GitHub repository
  `faizann24/Using-machine-learning-to-detect-malicious-URLs`
  (`data/data.csv`). Author's accompanying write-ups (referenced in the
  repository) describe aggregating malicious URLs from public
  threat-intelligence sources and clean URLs from popular-site lists.
- **URL downloaded**: `https://raw.githubusercontent.com/faizann24/Using-machine-learning-to-detect-malicious-URLs/master/data/data.csv`
- **License**: Public GitHub repository, no explicit license file found at
  time of download — used here strictly for non-commercial academic
  research/prototype purposes. Re-verify licensing before any
  redistribution or commercial use.
- **Local copy**: `backend/data/raw/url_dataset_raw.csv`
- **Records**: 420,464 raw rows (2 header-adjacent anomalies dropped);
  after de-duplication and label filtering, ~411K usable rows.
- **Fields**: `url` (raw string), `label` (`good`/`bad`).
- **Labels**: binary — `bad` (malicious, mapped to phishing class = 1) /
  `good` (legitimate).
- **Sampling**: a stratified random subsample (20,000 per class, seed=42)
  is used for training in this prototype for computational tractability.
  This is documented in `train_url_model.py` and reported in
  `url_model_meta.json` -> `metrics.sampled_from_total_rows`.
- **Preprocessing**: string-only feature extraction (Section 10) — URL
  length, domain/path structure, entropy, keyword/TLD heuristics, etc. The
  URL is **never fetched, resolved, or visited**.
- **Limitation**: labels are "malicious" broadly (this mix reportedly
  includes malware/drive-by and spam links alongside phishing links), not
  phishing-specific. As with the message dataset, this is used as the
  best available real, large, string-only-labelable proxy for
  "attacker-controlled URL" signal.

## 3. Profile modality — SYNTHETIC (no real dataset located)

- **Why no real dataset**: a systematic search (web search + GitHub probing
  of multiple candidate repositories, e.g. commonly-cited "Instagram Fake
  and Real Accounts" mirrors) did not turn up a dataset that (a) is
  freely redistributable, (b) reliably reachable from this build
  environment, and (c) is genuinely phishing-labeled rather than a
  general bot/fake-account-authenticity dataset. Bot/fake-account
  datasets that do exist publicly are a different construct
  (inauthentic-account detection) from "this account is being used to
  send phishing," and substituting one for the other without saying so
  would misrepresent the research evidence — which Section 2 of the spec
  explicitly forbids.
- **What was built instead**: `backend/data/synthetic_demo/generate_profile_synthetic.py`
  generates a rule-based synthetic dataset (4,000 rows) using widely
  published heuristics about inauthentic-account signals (new accounts,
  skewed follower/following ratios, incomplete profiles, numeric-heavy
  usernames), with **8% injected label noise** so classes are not
  trivially separable.
- **Status**: `SYNTHETIC DEMONSTRATION DATA — NOT FOR RESEARCH EVALUATION`.
  Every API response and UI element touching the profile model's output
  carries an `is_demo: true` flag / "DEMO / SYNTHETIC" badge.
- **To replace with real data**: obtain a dataset of social-media
  accounts labeled by verified phishing involvement (not just
  bot/inauthenticity), with columns matching
  `app/services/profile_service.FEATURE_ORDER` (or adapt the extractor),
  save it in place of `profile_synthetic.csv`, set `IS_DEMO = False` in
  `train_profile_model.py`, and retrain.

## 4. Fusion (multimodal) — SYNTHETIC (no joint dataset exists)

- **The core problem**: Section 4 of the spec explicitly prohibits
  artificially joining unrelated users, messages, and URLs and presenting
  them as one social-media event. The message dataset (SMS spam,
  2012, anonymized senders) and the URL dataset (crawled URL lists) share
  **no linkage** to each other or to any profile dataset — there is no
  way to honestly say "this profile sent this message containing this
  URL." No public dataset was located that provides such linked records.
- **What was built instead**: `backend/data/synthetic_demo/generate_fusion_synthetic.py`
  generates data **at the probability level** — simulated
  (profile_probability, message_probability, url_probability) triples for
  7 designed scenarios mirroring spec Section 17 (including Scenario 7,
  the compromised-legitimate-account case), with 7% label noise. The
  fusion model (logistic regression) learns a sensible combination rule
  from this, so the pipeline is fully functional end-to-end — but it is
  not evidence about real-world fusion performance.
- **Status**: `SYNTHETIC DEMONSTRATION DATA — NOT FOR RESEARCH EVALUATION`.
- **To replace with real data**: obtain (or construct via IRB-approved
  data collection) a dataset of real social-media phishing incidents where
  the sending account's profile, the message text, and any embedded URL
  were captured together from the *same* incident, label each modality
  and the overall incident, then retrain `train_fusion_model.py` against
  the real joint records (or better: retrain the unimodal models on
  matching real joint sub-samples so Experiments D-G in
  `docs/research_methodology.md` become answerable with real data).

## Research-mode gating

`backend/app/config.py` sets `RESEARCH_MODE=partial`. The Research page
(`GET /api/research/evaluate`, backed by
`backend/evaluation/generate_reports.py`) reflects this directly:
Experiments B (message) and C (URL) report real metrics; Experiment A
(profile) and G (full fusion) report synthetic-demo metrics, clearly
flagged; Experiments D, E, F report `UNAVAILABLE` because no dataset —
real or otherwise — legitimately answers them yet.

## Replaceability

Per Section 4's requirement that "the dataset layer must be replaceable,"
every training script in `backend/training/` reads its input from a
single documented file path and writes to `backend/models/saved/`. Swap
the CSV, adjust the `DATASET_NAME`/`IS_DEMO` constants at the top of the
script, and rerun — no other application code needs to change.
