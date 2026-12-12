from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
import json

from app.database.connection import get_db
from app.database import models as db_models
from app.models import profile_model, message_model, url_model, fusion_model

router = APIRouter()


@router.get("/model/status")
def model_status(db: Session = Depends(get_db)):
    def status_for(mod, name):
        loaded = mod.is_loaded()
        meta = mod.get_metadata() if loaded else {}
        return {
            "name": name,
            "trained": loaded,
            "version": meta.get("version"),
            "trained_at": meta.get("trained_at"),
            "dataset_name": meta.get("dataset_name"),
            "is_demo": meta.get("is_demo"),
            "metrics": meta.get("metrics"),
        }

    return {
        "profile_model": status_for(profile_model, "profile_model"),
        "message_model": status_for(message_model, "message_model"),
        "url_model": status_for(url_model, "url_model"),
        "fusion_model": status_for(fusion_model, "fusion_model"),
    }


@router.get("/model/versions")
def model_versions(db: Session = Depends(get_db)):
    """Full version history from the model_versions DB table (Section 6),
    as distinct from /model/status above which reports what's currently
    loaded in memory. Populated by
    backend/training/register_model_versions.py after training."""
    rows = (
        db.query(db_models.ModelVersion)
        .order_by(db_models.ModelVersion.model_name, db_models.ModelVersion.trained_at.desc())
        .all()
    )
    if not rows:
        return {
            "available": False,
            "message": "No model versions registered yet — run backend/training/register_model_versions.py after training.",
        }
    return {
        "available": True,
        "versions": [
            {
                "id": r.id,
                "model_name": r.model_name,
                "version": r.version,
                "trained_at": r.trained_at.isoformat(),
                "dataset_name": r.dataset_name,
                "is_demo": r.is_demo,
                "metrics": json.loads(r.metrics_json) if r.metrics_json else None,
            }
            for r in rows
        ],
    }
