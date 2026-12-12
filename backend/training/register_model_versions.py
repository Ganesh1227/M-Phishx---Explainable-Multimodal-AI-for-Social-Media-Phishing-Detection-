"""
Registers every trained model's metadata into the `model_versions` DB
table (Section 6). This was previously a defined-but-unused table — the
app read metadata straight from *_meta.json files. That's still how the
live prediction pipeline loads models (app/models/*.py), but the DB table
is now actually populated too, so it works as the persisted, queryable
registry the schema promises, and GET /api/model/status can report
historical versions, not just "whatever's currently loaded on disk."

Run this after any training script (or after retraining everything) via:
    python3 backend/training/register_model_versions.py

Idempotent-ish: each run inserts a new row per model (so version history
accumulates, matching model_versions being a proper history table, not a
single-row-per-model config table). Use routes_models.py's "latest per
model_name" query to get current state.
"""
import os
import sys
import json
import datetime

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.database.connection import SessionLocal, init_db  # noqa: E402
from app.database import models as db_models  # noqa: E402

MODELS_DIR = os.path.join("backend", "models", "saved")
MODEL_NAMES = ["profile_model", "message_model", "url_model", "fusion_model"]


def main():
    init_db()
    db = SessionLocal()
    registered = []
    try:
        for name in MODEL_NAMES:
            meta_path = os.path.join(MODELS_DIR, f"{name}_meta.json")
            if not os.path.exists(meta_path):
                print(f"[SKIP] {name}: no meta file found at {meta_path} (not trained yet)")
                continue
            with open(meta_path) as f:
                meta = json.load(f)

            row = db_models.ModelVersion(
                model_name=meta["model_name"],
                version=meta["version"],
                trained_at=datetime.datetime.fromisoformat(meta["trained_at"]),
                dataset_name=meta["dataset_name"],
                metrics_json=json.dumps(meta["metrics"]),
                is_demo=meta["is_demo"],
            )
            db.add(row)
            registered.append(name)
        db.commit()
    finally:
        db.close()

    print(f"[PASS] Registered {len(registered)} model version(s) into model_versions: {registered}")


if __name__ == "__main__":
    main()
