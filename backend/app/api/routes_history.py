from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import or_
from typing import Optional

from app.database.connection import get_db
from app.database import models as db_models

router = APIRouter()


@router.get("/analysis/history")
def history(
    db: Session = Depends(get_db),
    classification: Optional[str] = Query(None),
    q: Optional[str] = Query(None, description="Search analysis id, profile username, message text, or URL text"),
    sort: str = Query("created_at_desc"),
    limit: int = Query(50, le=500),
    offset: int = Query(0, ge=0),
):
    query = db.query(db_models.Analysis)
    if classification:
        query = query.filter(db_models.Analysis.classification == classification)

    if q:
        q = q.strip()
        query = query.outerjoin(db_models.ProfileAnalysis).outerjoin(db_models.MessageAnalysis).outerjoin(db_models.URLAnalysis)
        like = f"%{q}%"
        filters = [
            db_models.ProfileAnalysis.username.ilike(like),
            db_models.MessageAnalysis.message_text.ilike(like),
            db_models.URLAnalysis.url_text.ilike(like),
        ]
        if q.isdigit():
            filters.append(db_models.Analysis.id == int(q))
        query = query.filter(or_(*filters)).distinct()

    if sort == "created_at_asc":
        query = query.order_by(db_models.Analysis.created_at.asc())
    elif sort == "final_risk_desc":
        query = query.order_by(db_models.Analysis.final_risk.desc())
    elif sort == "final_risk_asc":
        query = query.order_by(db_models.Analysis.final_risk.asc())
    else:
        query = query.order_by(db_models.Analysis.created_at.desc())

    total = query.count()
    rows = query.offset(offset).limit(limit).all()

    items = []
    for a in rows:
        items.append({
            "id": a.id,
            "created_at": a.created_at.isoformat(),
            "final_risk": a.final_risk,
            "classification": a.classification,
            "profile_risk": a.profile_analysis.profile_risk if a.profile_analysis else None,
            "message_risk": a.message_analysis.message_risk if a.message_analysis else None,
            "url_risk": a.url_analysis.url_risk if a.url_analysis else None,
            "model_version": a.model_version,
            "is_demo": a.is_demo,
        })

    return {"total": total, "limit": limit, "offset": offset, "items": items}


@router.get("/dashboard/summary")
def dashboard_summary(db: Session = Depends(get_db)):
    total = db.query(db_models.Analysis).count()
    high = db.query(db_models.Analysis).filter(db_models.Analysis.classification == "HIGH_RISK").count()
    medium = db.query(db_models.Analysis).filter(db_models.Analysis.classification == "MEDIUM_RISK").count()
    low = db.query(db_models.Analysis).filter(db_models.Analysis.classification == "LOW_RISK").count()

    avg_risk = None
    if total > 0:
        rows = db.query(db_models.Analysis.final_risk).filter(db_models.Analysis.final_risk.isnot(None)).all()
        vals = [r[0] for r in rows if r[0] is not None]
        avg_risk = round(sum(vals) / len(vals), 2) if vals else None

    recent = (
        db.query(db_models.Analysis)
        .order_by(db_models.Analysis.created_at.desc())
        .limit(5)
        .all()
    )
    recent_out = [
        {"id": a.id, "created_at": a.created_at.isoformat(), "final_risk": a.final_risk, "classification": a.classification}
        for a in recent
    ]

    return {
        "total_analyses": total,
        "high_risk": high,
        "medium_risk": medium,
        "low_risk": low,
        "average_risk": avg_risk,
        "recent_analyses": recent_out,
    }
