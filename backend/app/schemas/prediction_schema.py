from pydantic import BaseModel
from typing import Optional, Dict, Any


class ModalityResult(BaseModel):
    available: bool
    risk_score: Optional[int] = None
    classification: Optional[str] = None
    prediction: Optional[str] = None
    probability: Optional[float] = None
    message: Optional[str] = None
    is_demo: Optional[bool] = None


class AnalysisResponse(BaseModel):
    analysis_id: int
    model_version: str
    final_risk: Optional[int]
    classification: Optional[str]
    risk_language: str
    profile: Dict[str, Any]
    message: Dict[str, Any]
    url: Dict[str, Any]
    fusion: Dict[str, Any]
    explanations: Dict[str, Any]
