"""
Risk scoring utilities.

Per spec Section 12: risk scores must be derived from actual model output
(predict_proba), never hard-coded. Thresholds are configurable via
app.config.settings rather than hard-coded literals scattered in code.
"""
from app.config import settings


def probability_to_risk_score(probability: float) -> int:
    """Convert a model's phishing-class probability (0.0-1.0) into a 0-100
    integer risk score. This is a deterministic, documented linear mapping —
    not a fabricated number."""
    probability = max(0.0, min(1.0, float(probability)))
    return round(probability * 100)


def classify_risk(risk_score: int) -> str:
    if risk_score <= settings.risk_low_max:
        return "LOW_RISK"
    elif risk_score <= settings.risk_medium_max:
        return "MEDIUM_RISK"
    else:
        return "HIGH_RISK"


def risk_language(classification: str) -> str:
    """Non-deterministic, non-alarmist language per Section 12."""
    mapping = {
        "LOW_RISK": "Few or no indicators associated with phishing were detected.",
        "MEDIUM_RISK": "Some indicators associated with phishing were detected. Manual review is recommended.",
        "HIGH_RISK": "Multiple indicators associated with phishing were detected. Exercise caution.",
    }
    return mapping.get(classification, "Risk level could not be determined.")
