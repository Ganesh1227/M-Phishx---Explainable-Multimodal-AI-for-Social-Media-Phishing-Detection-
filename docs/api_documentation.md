# API Documentation

Base URL (dev): `http://127.0.0.1:8000/api`

All responses are JSON. Validation errors return HTTP 422 with
`{"detail": "..."}`. Unexpected server errors return HTTP 500 with
`{"detail": "Internal server error."}` (details are logged server-side,
never leaked to the client).

---

## `GET /health`

Health check + model-loaded status.

```json
{
  "status": "ok",
  "app": "M-PhishX",
  "models_loaded": {"profile": true, "message": true, "url": true, "fusion": true}
}
```

---

## `POST /analyze`

Full multimodal analysis. Persists the result and returns it.

**Request**
```json
{
  "profile": {
    "username": "john_doe92",
    "account_age_days": 900,
    "followers": 540,
    "following": 320,
    "posts": 210,
    "verified": false,
    "bio_present": true
  },
  "message": "URGENT! Your account has been suspended. Verify your password immediately!",
  "url": "http://secure-login-paypal.verify-account.tk/update.php?user=1"
}
```

**Response** (200)
```json
{
  "analysis_id": 1,
  "model_version": "mphishx-v1",
  "final_risk": 89,
  "classification": "HIGH_RISK",
  "risk_language": "Multiple indicators associated with phishing were detected. Exercise caution.",
  "is_demo": true,
  "profile": { "available": true, "risk_score": 24, "classification": "LOW_RISK", "prediction": "legitimate", "probability": 0.24, "features": {"...": "..."}, "is_demo": true },
  "message": { "available": true, "risk_score": 79, "classification": "HIGH_RISK", "prediction": "phishing", "probability": 0.79, "is_demo": false },
  "url":     { "available": true, "risk_score": 94, "classification": "HIGH_RISK", "prediction": "phishing", "probability": 0.94, "is_demo": false },
  "fusion":  { "available": true, "final_risk": 89, "classification": "HIGH_RISK", "prediction": "phishing", "probability": 0.89, "is_demo": true },
  "explanations": { "profile": [...], "message": [...], "url": [...] }
}
```

If any underlying model isn't trained, that modality's object becomes
`{"available": false, "message": "Model not trained — evaluation unavailable."}`
and fusion imputes that modality's probability at a neutral 0.5.

---

## `POST /analyze/profile`

**Request**: `{"profile": { ... same shape as above ... }}`
**Response**: single-modality result, same shape as `profile` above plus
an `explanations` array. Not persisted to `analyses` (use `/analyze` for
a persisted record).

## `POST /analyze/message`

**Request**: `{"message": "some text"}`
**Response**: single-modality result with `auxiliary_features` (urgency
hits, credential hits, etc.) and `explanations`.

## `POST /analyze/url`

**Request**: `{"url": "http://example.com/..."}`
**Response**: single-modality result with `features` (the 18 structural
URL features) and `explanations`. **The URL is never fetched.**

---

## `GET /analysis/{id}`

Fetch a previously persisted analysis by id.

**Response** (200): full record including `explanations` as a flat list
of `{modality, feature, contribution, explanation_text}`.
**404** if the id doesn't exist.

---

## `GET /analysis/history`

Query params: `classification` (`LOW_RISK`/`MEDIUM_RISK`/`HIGH_RISK`,
optional), `q` (optional — substring search across profile username,
message text, URL text, and exact numeric analysis ID), `sort`
(`created_at_desc` default, `created_at_asc`, `final_risk_desc`,
`final_risk_asc`), `limit` (default 50, max 500), `offset` (default 0).

**Response**
```json
{"total": 12, "limit": 50, "offset": 0, "items": [{"id": 1, "created_at": "...", "final_risk": 89, "classification": "HIGH_RISK", "profile_risk": 24, "message_risk": 79, "url_risk": 94, "model_version": "mphishx-v1", "is_demo": true}]}
```

---

## `GET /dashboard/summary`

```json
{"total_analyses": 12, "high_risk": 4, "medium_risk": 3, "low_risk": 5, "average_risk": 46.2, "recent_analyses": [...]}
```

---

## `GET /model/status`

Per-model **currently loaded in memory** state, version, training date,
dataset name, `is_demo` flag, and metrics — read directly from the
metadata saved at training time, never recomputed.

## `GET /model/versions`

Full **version history** from the `model_versions` DB table (Section 6),
as distinct from `/model/status` above. Populated by running
`backend/training/register_model_versions.py` after training — a
separate step from training itself, since it needs a DB connection and
you may want to retrain several times before committing a new registry
row.

```json
{"available": true, "versions": [{"id": 1, "model_name": "profile_model", "version": "1.0.0-demo", "trained_at": "...", "dataset_name": "...", "is_demo": true, "metrics": {...}}, ...]}
```

If nothing has been registered yet: `{"available": false, "message": "..."}`.

---

## Rate limiting (Section 26)

`POST` requests to any `/analyze*` endpoint are limited to **30 requests
per 60 seconds per client IP** (fixed-window, in-memory — see
`app/utils/rate_limit.py`). Exceeding it returns:

```json
HTTP 429
{"detail": "Rate limit exceeded: max 30 analysis requests per 60s. Please slow down."}
```

---

## `GET /research/evaluate`

Serves `backend/evaluation/research_report.json` (built by
`backend/evaluation/generate_reports.py`). If that file doesn't exist
yet:

```json
{"available": false, "message": "Research evaluation unavailable — train models using research data (run backend/training/*.py and backend/evaluation/generate_reports.py)."}
```

Otherwise returns the research question, an honest `answer_status`
string, and per-experiment (A-G) status/dataset/metrics — see
`docs/research_methodology.md` for what each status means.
