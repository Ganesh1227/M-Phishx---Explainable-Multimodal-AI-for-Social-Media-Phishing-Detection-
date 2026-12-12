from app.services import profile_service, message_service, url_service
from app.models import profile_model, message_model, url_model, fusion_model
from app.utils.risk_score import probability_to_risk_score, classify_risk


def run_full_analysis(profile_payload: dict, message_text: str, url_text: str) -> dict:
    """Runs all three modality models plus late fusion. Any modality whose
    model is not trained yields explicit None values and a
    'Model not trained' flag rather than a fabricated score (Section 2)."""

    result = {
        "profile": {"available": False},
        "message": {"available": False},
        "url": {"available": False},
        "fusion": {"available": False},
    }

    # --- Profile ---
    profile_features = profile_service.extract_profile_features(profile_payload)
    p_proba, p_label, p_importance = profile_model.predict(profile_features)
    if p_proba is not None:
        p_risk = probability_to_risk_score(p_proba)
        result["profile"] = {
            "available": True,
            "risk_score": p_risk,
            "classification": classify_risk(p_risk),
            "prediction": p_label,
            "probability": round(p_proba, 4),
            "features": profile_features,
            "feature_importance": p_importance,
            "is_demo": profile_model.get_metadata().get("is_demo", True),
        }
    else:
        result["profile"] = {"available": False, "message": "Model not trained — evaluation unavailable.", "features": profile_features}

    # --- Message ---
    msg_pre = message_service.preprocess(message_text)
    m_proba, m_label, m_terms = message_model.predict(msg_pre["text_for_vectorizer"])
    if m_proba is not None:
        m_risk = probability_to_risk_score(m_proba)
        result["message"] = {
            "available": True,
            "risk_score": m_risk,
            "classification": classify_risk(m_risk),
            "prediction": m_label,
            "probability": round(m_proba, 4),
            "auxiliary_features": {k: v for k, v in msg_pre.items() if k not in ("normalized_text", "text_for_vectorizer")},
            "top_terms": m_terms,
            "is_demo": message_model.get_metadata().get("is_demo", False),
        }
    else:
        result["message"] = {"available": False, "message": "Model not trained — evaluation unavailable."}

    # --- URL ---
    url_features = url_service.extract_url_features(url_text)
    u_proba, u_label, u_importance = url_model.predict(url_features)
    if u_proba is not None:
        u_risk = probability_to_risk_score(u_proba)
        result["url"] = {
            "available": True,
            "risk_score": u_risk,
            "classification": classify_risk(u_risk),
            "prediction": u_label,
            "probability": round(u_proba, 4),
            "features": url_features,
            "feature_importance": u_importance,
            "is_demo": url_model.get_metadata().get("is_demo", False),
        }
    else:
        result["url"] = {"available": False, "message": "Model not trained — evaluation unavailable.", "features": url_features}

    # --- Fusion ---
    p_p = result["profile"]["probability"] if result["profile"]["available"] else None
    m_p = result["message"]["probability"] if result["message"]["available"] else None
    u_p = result["url"]["probability"] if result["url"]["available"] else None

    f_proba, f_label = fusion_model.predict(p_p, m_p, u_p)
    if f_proba is not None:
        f_risk = probability_to_risk_score(f_proba)
        result["fusion"] = {
            "available": True,
            "final_risk": f_risk,
            "classification": classify_risk(f_risk),
            "prediction": f_label,
            "probability": round(f_proba, 4),
            "modalities_used": {
                "profile": result["profile"]["available"],
                "message": result["message"]["available"],
                "url": result["url"]["available"],
            },
            "is_demo": fusion_model.get_metadata().get("is_demo", True),
        }
    else:
        result["fusion"] = {"available": False, "message": "Model not trained — evaluation unavailable."}

    return result
