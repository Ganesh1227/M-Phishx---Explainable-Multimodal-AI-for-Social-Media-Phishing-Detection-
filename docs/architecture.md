# Architecture

## High-level flow

```
React Frontend (Vite, port 5173)
        │  Axios, proxied /api/* -> FastAPI
        ▼
FastAPI Backend (Uvicorn, port 8000)
        │
        ├─ app/api/routes_analysis.py   (analyze, analyze/{profile,message,url}, analysis/{id})
        ├─ app/api/routes_history.py    (history, dashboard/summary)
        ├─ app/api/routes_models.py     (model/status)
        ├─ app/api/routes_research.py   (research/evaluate)
        │
        ├─ app/services/*.py            (feature extraction — pure functions)
        ├─ app/models/*.py              (loads joblib models once at startup, predicts)
        ├─ app/services/fusion_service.py    (orchestrates the 3 modalities + fusion)
        ├─ app/services/explainability_service.py (builds explanations from real model output)
        │
        ▼
SQLAlchemy ORM (app/database/models.py)
        ▼
SQLite (dev/default) or MySQL (production — 1-line swap, see config.py)
```

## Request lifecycle for `POST /api/analyze`

1. Pydantic validates the request shape (`schemas/analysis_schema.py`).
2. `app/utils/validators.py` re-validates business rules (length limits,
   numeric sanity) and raises `ValidationError` -> HTTP 422 on failure.
3. `fusion_service.run_full_analysis()`:
   a. `profile_service.extract_profile_features()` -> `profile_model.predict()`
   b. `message_service.preprocess()` -> `message_model.predict()`
   c. `url_service.extract_url_features()` -> `url_model.predict()`
   d. `fusion_model.predict()` combines the three probabilities (any
      unavailable modality is imputed at 0.5, not silently dropped)
4. For each available modality, `explainability_service.build_explanations()`
   turns the model's raw `feature_importances_` / term coefficients into
   human-readable explanation records.
5. The full result (analysis + per-modality rows + explanations) is
   persisted via SQLAlchemy in a single transaction.
6. The response includes `is_demo` at the top level and per-modality, so
   the frontend can render the "DEMO / SYNTHETIC" banner correctly.

## Model loading (Section 22)

Models are loaded exactly once, in `app/main.py`'s FastAPI `startup`
event, via `app/models/{profile,message,url,fusion}_model.py`'s `load()`
functions. They are **never retrained per-request**. If a model file is
missing, `is_loaded()` returns `False` and every prediction call returns
`(None, None, None)`, which the API surfaces as
`{"available": false, "message": "Model not trained — evaluation unavailable."}`
rather than fabricating a score.

## Database schema

See `database/schema.sql` for the canonical MySQL DDL and
`backend/app/database/models.py` for the SQLAlchemy ORM models that
generate the equivalent SQLite schema used by default in this build.
Six tables: `analyses`, `profile_analysis`, `message_analysis`,
`url_analysis`, `explanations`, `model_versions`.

## Why SQLite instead of MySQL (documented deviation)

The build/verification environment for this prototype has no MySQL
server available and no way to provision one. The application talks to
the database exclusively through SQLAlchemy's ORM/Core layer, so this is
a one-line configuration change (`DATABASE_URL` in `.env`) plus adding
`PyMySQL` to `requirements.txt` — no application code changes are
required. See `app/config.py`'s module docstring for the exact steps.

## Frontend architecture

- **Vite + React 18**, functional components + hooks only.
- `src/services/api.js` centralizes all Axios calls.
- `src/pages/*.jsx`: Dashboard, Analyze, Result, History, Research —
  one per spec Section 18-21.
- `src/components/*.jsx`: `RiskBadge`, `DemoBadge`, `ModalityCard` —
  shared presentational pieces so the DEMO/SYNTHETIC flag is rendered
  consistently everywhere model output appears.
- Dev server proxies `/api/*` to `http://127.0.0.1:8000` (see
  `vite.config.js`) so the frontend and backend can be developed against
  each other with no CORS friction; CORS is still configured on the
  backend (`app/config.py` -> `cors_origins`) for direct cross-origin use.

## Replaceable dataset layer

Every `backend/training/train_*_model.py` script reads from exactly one
documented input path and writes to `backend/models/saved/`. Swapping in
a new dataset for any modality requires editing only that one script
(input path + a couple of documented constants), never the API, services,
or frontend. See `docs/dataset_documentation.md`, "Replaceability."
