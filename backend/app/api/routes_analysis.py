import json
import logging
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.database import models as db_models
from app.schemas.analysis_schema import AnalyzeRequest, MessageOnlyRequest, URLOnlyRequest, ProfileOnlyRequest
from app.services import fusion_service, profile_service, message_service, url_service, explainability_service
from app.models import profile_model, message_model, url_model, fusion_model
from app.utils.validators import validate_message, validate_url, validate_profile, ValidationError
from app.utils.risk_score import risk_language

logger = logging.getLogger("mphishx")
router = APIRouter()

MODEL_VERSION_STRING = "mphishx-v1"


@router.post("/analyze")
def analyze(req: AnalyzeRequest, db: Session = Depends(get_db)):
    try:
        message_text = validate_message(req.message)
        url_text = validate_url(req.url)
        profile_payload = validate_profile(req.profile.model_dump())
    except ValidationError as e:
        raise HTTPException(status_code=422, detail=str(e))

    try:
        result = fusion_service.run_full_analysis(profile_payload, message_text, url_text)
    except Exception as e:
        logger.exception("Analysis pipeline failed")
        raise HTTPException(status_code=500, detail=f"Analysis failed: {e}")

    is_demo = any([
        result["profile"].get("is_demo"),
        result["message"].get("is_demo"),
        result["url"].get("is_demo"),
        result["fusion"].get("is_demo"),
    ])

    analysis = db_models.Analysis(
        model_version=MODEL_VERSION_STRING,
        final_risk=result["fusion"].get("final_risk"),
        classification=result["fusion"].get("classification"),
        is_demo=is_demo,
    )
    db.add(analysis)
    db.flush()

    if result["profile"]["available"]:
        db.add(db_models.ProfileAnalysis(
            analysis_id=analysis.id,
            profile_risk=result["profile"]["risk_score"],
            prediction=result["profile"]["prediction"],
            raw_features_json=json.dumps(result["profile"]["features"]),
            username=(profile_payload.get("username") or "")[:64],
            is_demo=bool(result["profile"].get("is_demo")),
        ))
    if result["message"]["available"]:
        db.add(db_models.MessageAnalysis(
            analysis_id=analysis.id,
            message_risk=result["message"]["risk_score"],
            prediction=result["message"]["prediction"],
            raw_features_json=json.dumps(result["message"]["auxiliary_features"]),
            message_text=message_text[:256],
            is_demo=bool(result["message"].get("is_demo")),
        ))
    if result["url"]["available"]:
        db.add(db_models.URLAnalysis(
            analysis_id=analysis.id,
            url_risk=result["url"]["risk_score"],
            prediction=result["url"]["prediction"],
            raw_features_json=json.dumps(result["url"]["features"]),
            url_text=url_text[:512],
            is_demo=bool(result["url"].get("is_demo")),
        ))

    explanations_out = {}
    if result["profile"]["available"]:
        exp = explainability_service.build_explanations("profile", result["profile"].get("feature_importance", {}))
        explanations_out["profile"] = exp
        for e in exp:
            db.add(db_models.Explanation(analysis_id=analysis.id, modality="profile", **e))
    if result["message"]["available"]:
        exp = explainability_service.build_explanations("message", result["message"].get("top_terms", {}))
        explanations_out["message"] = exp
        for e in exp:
            db.add(db_models.Explanation(analysis_id=analysis.id, modality="message", **e))
    if result["url"]["available"]:
        exp = explainability_service.build_explanations("url", result["url"].get("feature_importance", {}))
        explanations_out["url"] = exp
        for e in exp:
            db.add(db_models.Explanation(analysis_id=analysis.id, modality="url", **e))

    db.commit()

    classification = result["fusion"].get("classification")
    return {
        "analysis_id": analysis.id,
        "model_version": MODEL_VERSION_STRING,
        "final_risk": result["fusion"].get("final_risk"),
        "classification": classification,
        "risk_language": risk_language(classification) if classification else "Model not trained — evaluation unavailable.",
        "is_demo": is_demo,
        "profile": result["profile"],
        "message": result["message"],
        "url": result["url"],
        "fusion": result["fusion"],
        "explanations": explanations_out,
    }


@router.post("/analyze/profile")
def analyze_profile(req: ProfileOnlyRequest):
    try:
        payload = validate_profile(req.profile.model_dump())
    except ValidationError as e:
        raise HTTPException(status_code=422, detail=str(e))

    features = profile_service.extract_profile_features(payload)
    proba, label, importance = profile_model.predict(features)
    if proba is None:
        return {"available": False, "message": "Model not trained — evaluation unavailable.", "features": features}
    from app.utils.risk_score import probability_to_risk_score, classify_risk
    risk = probability_to_risk_score(proba)
    return {
        "available": True, "risk_score": risk, "classification": classify_risk(risk),
        "prediction": label, "probability": round(proba, 4), "features": features,
        "explanations": explainability_service.build_explanations("profile", importance),
    }


@router.post("/analyze/message")
def analyze_message(req: MessageOnlyRequest):
    try:
        text = validate_message(req.message)
    except ValidationError as e:
        raise HTTPException(status_code=422, detail=str(e))

    pre = message_service.preprocess(text)
    proba, label, terms = message_model.predict(pre["text_for_vectorizer"])
    if proba is None:
        return {"available": False, "message": "Model not trained — evaluation unavailable."}
    from app.utils.risk_score import probability_to_risk_score, classify_risk
    risk = probability_to_risk_score(proba)
    return {
        "available": True, "risk_score": risk, "classification": classify_risk(risk),
        "prediction": label, "probability": round(proba, 4),
        "auxiliary_features": {k: v for k, v in pre.items() if k not in ("normalized_text", "text_for_vectorizer")},
        "explanations": explainability_service.build_explanations("message", terms),
    }


@router.post("/analyze/url")
def analyze_url(req: URLOnlyRequest):
    try:
        url_text = validate_url(req.url)
    except ValidationError as e:
        raise HTTPException(status_code=422, detail=str(e))

    features = url_service.extract_url_features(url_text)
    proba, label, importance = url_model.predict(features)
    if proba is None:
        return {"available": False, "message": "Model not trained — evaluation unavailable.", "features": features}
    from app.utils.risk_score import probability_to_risk_score, classify_risk
    risk = probability_to_risk_score(proba)
    return {
        "available": True, "risk_score": risk, "classification": classify_risk(risk),
        "prediction": label, "probability": round(proba, 4), "features": features,
        "explanations": explainability_service.build_explanations("url", importance),
    }


@router.get("/analysis/{analysis_id}")
def get_analysis(analysis_id: int, db: Session = Depends(get_db)):
    analysis = db.query(db_models.Analysis).filter(db_models.Analysis.id == analysis_id).first()
    if not analysis:
        raise HTTPException(status_code=404, detail="Analysis not found.")

    explanations = db.query(db_models.Explanation).filter(db_models.Explanation.analysis_id == analysis_id).all()

    return {
        "id": analysis.id,
        "created_at": analysis.created_at.isoformat(),
        "model_version": analysis.model_version,
        "final_risk": analysis.final_risk,
        "classification": analysis.classification,
        "is_demo": analysis.is_demo,
        "profile": {
            "risk": analysis.profile_analysis.profile_risk if analysis.profile_analysis else None,
            "prediction": analysis.profile_analysis.prediction if analysis.profile_analysis else None,
            "features": json.loads(analysis.profile_analysis.raw_features_json) if analysis.profile_analysis else None,
            "is_demo": analysis.profile_analysis.is_demo if analysis.profile_analysis else None,
        },
        "message": {
            "risk": analysis.message_analysis.message_risk if analysis.message_analysis else None,
            "prediction": analysis.message_analysis.prediction if analysis.message_analysis else None,
            "features": json.loads(analysis.message_analysis.raw_features_json) if analysis.message_analysis else None,
            "is_demo": analysis.message_analysis.is_demo if analysis.message_analysis else None,
        },
        "url": {
            "risk": analysis.url_analysis.url_risk if analysis.url_analysis else None,
            "prediction": analysis.url_analysis.prediction if analysis.url_analysis else None,
            "features": json.loads(analysis.url_analysis.raw_features_json) if analysis.url_analysis else None,
            "is_demo": analysis.url_analysis.is_demo if analysis.url_analysis else None,
        },
        "explanations": [
            {"modality": e.modality, "feature": e.feature, "contribution": e.contribution, "explanation_text": e.explanation_text}
            for e in explanations
        ],
    }
