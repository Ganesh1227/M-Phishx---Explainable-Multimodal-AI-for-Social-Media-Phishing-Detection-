"""
Research page API (Sections 21, 29).

Serves the actual metrics/reports written to disk by
backend/evaluation/generate_reports.py during training. Never computes or
fabricates numbers inline — if the report file is missing, it reports
"unavailable" explicitly.
"""
import json
import os
from fastapi import APIRouter

router = APIRouter()

REPORT_PATH = os.path.join("backend", "evaluation", "research_report.json")


@router.get("/research/evaluate")
def research_evaluate():
    if not os.path.exists(REPORT_PATH):
        return {
            "available": False,
            "message": "Research evaluation unavailable — train models using research data "
                       "(run backend/training/*.py and backend/evaluation/generate_reports.py).",
        }
    with open(REPORT_PATH, "r") as f:
        report = json.load(f)
    return {"available": True, **report}
