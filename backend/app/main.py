import logging
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import settings
from app.database.connection import init_db
from app.models import profile_model, message_model, url_model, fusion_model
from app.api import routes_analysis, routes_history, routes_research, routes_models
from app.utils.rate_limit import RateLimitMiddleware

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("mphishx")

app = FastAPI(title=settings.app_name, version="1.0.0")

app.add_middleware(RateLimitMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup():
    init_db()
    profile_model.load()
    message_model.load()
    url_model.load()
    fusion_model.load()
    logger.info(
        "Model status at startup — profile:%s message:%s url:%s fusion:%s",
        profile_model.is_loaded(), message_model.is_loaded(),
        url_model.is_loaded(), fusion_model.is_loaded(),
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled exception")
    return JSONResponse(status_code=500, content={"detail": "Internal server error."})


@app.get("/api/health")
def health():
    return {
        "status": "ok",
        "app": settings.app_name,
        "models_loaded": {
            "profile": profile_model.is_loaded(),
            "message": message_model.is_loaded(),
            "url": url_model.is_loaded(),
            "fusion": fusion_model.is_loaded(),
        },
    }


# NOTE: routes_history (which owns the static path /analysis/history) MUST
# be registered before routes_analysis (which owns the dynamic path
# /analysis/{analysis_id}). FastAPI matches routes in registration order,
# so registering the dynamic path first would shadow the static one.
app.include_router(routes_history.router, prefix=settings.api_v1_prefix)
app.include_router(routes_analysis.router, prefix=settings.api_v1_prefix)
app.include_router(routes_research.router, prefix=settings.api_v1_prefix)
app.include_router(routes_models.router, prefix=settings.api_v1_prefix)
