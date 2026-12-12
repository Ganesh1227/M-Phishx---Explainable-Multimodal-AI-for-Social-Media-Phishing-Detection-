# Research Methodology

## Research Question

> Does combining user-profile, message-content, and URL evidence improve
> phishing detection compared with using individual modalities alone?

## Honest answer given the available data

**This prototype cannot fully answer the research question from real
data.** Real, independent evaluation is only available for two unimodal
experiments (Message-only, URL-only). No verified real dataset exists for
the Profile modality or for any multimodal combination. See
`dataset_documentation.md` for the full explanation of why, and what a
real-data study would require. What follows documents the methodology
that *was* actually applied, and the methodology a completed study would
need.

## Datasets

See `dataset_documentation.md` for full sourcing, licensing, and
limitations. Summary:

| Modality | Dataset | Type |
|---|---|---|
| Message | SMS Spam Collection v.1 | Real |
| URL | faizann24 malicious-URLs dataset | Real |
| Profile | Generated synthetic | Synthetic |
| Fusion | Generated synthetic (probability-level) | Synthetic |

## Preprocessing

- **Message**: whitespace normalization, URL-token substitution
  (so the vectorizer doesn't memorize specific domains), duplicate
  removal, TF-IDF (unigrams+bigrams, max 5,000 features, `min_df=2`)
  fit **only** on the training split.
- **URL**: string-only parsing (never fetched/visited) into 18 structural
  features: length, dot/hyphen/digit counts, subdomain count, query
  param count, special-char count, HTTPS flag, IP-hostname flag, `@`
  flag, percent-encoding flag, punycode flag, Shannon entropy,
  double-slash-redirect flag, suspicious-keyword count, suspicious-TLD
  flag.
- **Profile**: 10 features — account age, followers, following, posts,
  follower/following ratio (guarded against divide-by-zero), profile
  completeness, bio presence, verification status, username length,
  username digit ratio.

## Features

Full feature lists live in the respective `app/services/*.py` modules
(`FEATURE_ORDER` constants), which are the single source of truth so
training and inference can never drift apart.

## Models

| Modality | Algorithm | Rationale |
|---|---|---|
| Profile | Random Forest (200 trees, max_depth=10, class_weight=balanced) | Handles mixed-scale numeric features well, gives feature_importances_ for XAI |
| Message | TF-IDF + Logistic Regression (class_weight=balanced) | Standard, interpretable baseline for text classification (coefficients give per-term contribution) |
| URL | Random Forest (300 trees, max_depth=16, class_weight=balanced) | Same rationale as profile; handles the nonlinear structural-feature interactions well |
| Fusion | Logistic Regression over [profile_proba, message_proba, url_proba] | Simple, interpretable late-fusion baseline; coefficients directly show each modality's learned weight, rather than the spec-prohibited hand-picked weights |

All models use `random_state=42` for reproducibility. Class imbalance is
handled with `class_weight="balanced"` rather than naive resampling.

## Fusion strategy

**Late fusion**: each modality model produces an independent phishing
probability; the fusion model combines those three probabilities (not
raw features) into a final probability. This was chosen over early
fusion (concatenating raw features) because (a) it lets each modality be
evaluated and explained independently — required by Section 8, and (b) it
degrades gracefully when a modality is missing (imputed as neutral 0.5
rather than crashing), matching Section 8's requirement that profile
signals feed the model rather than hard-coded rules.

## Data leakage prevention (Section 24)

- The TF-IDF vectorizer is `fit_transform`'d only on the training split;
  the test split only ever sees `.transform()`.
- All train/test splits use `train_test_split(..., stratify=y,
  random_state=42)` for reproducibility and balanced class representation
  in both splits.
- Duplicate rows are dropped before splitting (`drop_duplicates`) in both
  the message and URL training scripts.
- Feature extraction functions (`extract_profile_features`,
  `extract_url_features`) are pure functions of their input row — they
  never see the label, so there is no way for label information to leak
  into the features.

## Experimental design (Section 14)

Seven experiments are defined, matching spec Section 14:

- **A** Profile only
- **B** Message only
- **C** URL only
- **D** Profile + Message
- **E** Message + URL
- **F** Profile + URL
- **G** Profile + Message + URL (proposed full approach)

As documented in `dataset_documentation.md`, only A, B, C, and G are
currently computable (A and G on synthetic data only; B and C on real
data). D, E, F require paired real records from two/three modalities of
the same event, which do not exist in any dataset located for this
project, and are reported as `UNAVAILABLE` rather than fabricated.

**Consequently, the full multimodal model is not assumed — and cannot yet
be shown — to outperform the unimodal experiments** (per spec Section
14's explicit instruction not to assume this). Determining that would
require the real joint dataset described in `dataset_documentation.md`.

## Evaluation metrics (Section 15)

Accuracy, Precision, Recall, F1-score, ROC-AUC, and confusion matrix are
computed for every trained model (see `backend/training/*.py`). Class
distribution is recorded alongside every metric set so a reader can judge
whether accuracy alone would be misleading.

## Explainable AI (Section 13)

- **Profile / URL** (Random Forest): `feature_importances_`, which are
  global (per-model) rather than per-prediction. Displayed per-analysis
  as "this is one of the features the model relies on most," not "this
  specific value caused this specific score" (a SHAP-level explanation
  would be needed for the latter — SHAP is listed as a future upgrade
  path in `app/services/explainability_service.py` but was not wired in
  for this build to keep the dependency surface small; the fallback path
  described in spec Section 13 — feature importance — is what ships).
- **Message** (Logistic Regression): per-prediction term contributions,
  computed as `coefficient × TF-IDF weight` for each term actually
  present in the message — this *is* prediction-specific, unlike the
  Random Forest fallback above.

## Known limitations

1. No real dataset for the Profile modality or any multimodal
   combination (see `dataset_documentation.md`).
2. Message and URL "phishing" labels are both proxies (general spam /
   general malicious-URL), not phishing-specific ground truth.
3. URL model trained on a stratified 40K-row subsample of the full 411K
   real dataset for tractability in this prototype environment.
4. SHAP was not integrated (feature_importances_ / coefficients used as
   the documented fallback per Section 13).
5. Model performance will drift as real-world phishing tactics evolve;
   no continuous retraining pipeline is implemented in this prototype.
