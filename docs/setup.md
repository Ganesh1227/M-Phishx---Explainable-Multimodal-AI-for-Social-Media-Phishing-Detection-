# Setup

Exact commands to install, configure, train, run, and test M-PhishX.

## Prerequisites

- Python 3.11+ (tested on 3.12)
- Node.js 18+ and npm
- (Optional) MySQL 8+ if you want to deploy against real MySQL instead of
  the default SQLite — see `app/config.py`.

## 1. Install backend dependencies

```bash
cd M-PhishX
pip install -r backend/requirements.txt --break-system-packages
```

(Drop `--break-system-packages` if you're using a virtualenv, which is
recommended for a real deployment:)

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt
```

## 2. Configure environment

```bash
cp .env.example .env
# edit .env if you want to point at MySQL instead of the SQLite default
```

## 3. Datasets

Real datasets for the Message and URL modalities are expected at:
- `backend/data/raw/sms_spam_raw.csv`
- `backend/data/raw/url_dataset_raw.csv`

If you're starting from this delivered ZIP, they're already included. If
you need to re-fetch them:

```bash
curl -sL -o backend/data/raw/sms_spam_raw.csv \
  https://raw.githubusercontent.com/mohitgupta-1O1/Kaggle-SMS-Spam-Collection-Dataset-/master/spam.csv

curl -sL -o backend/data/raw/url_dataset_raw.csv \
  https://raw.githubusercontent.com/faizann24/Using-machine-learning-to-detect-malicious-URLs/master/data/data.csv
```

Generate the synthetic demo datasets (profile + fusion):

```bash
python3 backend/data/synthetic_demo/generate_profile_synthetic.py
python3 backend/data/synthetic_demo/generate_fusion_synthetic.py
```

## 4. Train all models

Run from the `M-PhishX/` project root (paths in the scripts are relative
to this root):

```bash
python3 backend/training/train_profile_model.py
python3 backend/training/train_message_model.py
python3 backend/training/train_url_model.py
python3 backend/training/train_fusion_model.py
python3 backend/evaluation/generate_reports.py
python3 backend/training/register_model_versions.py
```

Each script prints `[PASS]` and the actual computed metrics, or
`[FAIL]` with a reason, to stdout. Trained models land in
`backend/models/saved/*.joblib`. The last step populates the
`model_versions` DB table (queryable via `GET /api/model/versions`) —
it's separate from training itself since it needs a DB connection and
you may re-run training several times before wanting a new DB row.

## 5. Initialize the database

The database (SQLite by default) is created automatically on backend
startup (`init_db()` in `app/main.py`). No manual step needed. To inspect
the schema for a MySQL deployment, see `database/schema.sql`.

## 6. Start the backend

```bash
python3 -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
```

Verify: `curl http://127.0.0.1:8000/api/health`

## 7. Install and start the frontend

```bash
cd frontend
npm install
npm run dev
```

Open `http://127.0.0.1:5173`. The dev server proxies `/api/*` to the
backend on port 8000 (see `frontend/vite.config.js`).

For a production build:
```bash
npm run build   # outputs to frontend/dist/
npm run preview # serves the production build locally
```

## 8. Run tests

```bash
cd M-PhishX
python3 -m pytest tests/ -v
```

## Troubleshooting

- **`Model not trained — evaluation unavailable.`** appears everywhere:
  you skipped step 4. Run the training scripts.
- **Frontend loads but API calls fail with connection errors**: the
  backend (step 6) isn't running, or isn't on port 8000.
- **`/api/analysis/history` returns 404 or matches the wrong route**:
  you're running an older build — this was a real bug found and fixed
  during verification (see `docs/architecture.md` and the final
  verification report in `README.md`); make sure `routes_history` is
  registered before `routes_analysis` in `app/main.py`.
