from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import HTTPException, RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from sm import __version__
from sm import db as db_mod
from sm.authentication.router import router as tokens_router
from sm.bootstrap import ensure_bootstrap
from sm.parameters.router import router as parameters_router
from sm.redis_client import redis_ping
from sm.response import api_response
from sm.secrets.router import router as secrets_router
from sm.settings import get_settings
from sm.tenancy.router import router as firms_router

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    settings = get_settings()
    db = db_mod.SessionLocal()
    try:
        ensure_bootstrap(db, settings)
    finally:
        db.close()
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=settings.app_name,
        version=__version__,
        description="Secrets Manager + Parameter Store API",
        lifespan=lifespan,
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
    )

    origins = [o.strip() for o in settings.cors_origins.split(",") if o.strip()]
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins or ["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.exception_handler(HTTPException)
    async def http_exc_handler(_request: Request, exc: HTTPException):
        detail = exc.detail
        if isinstance(detail, dict) and "status" in detail and "message" in detail:
            return JSONResponse(status_code=exc.status_code, content=detail)
        return api_response(status=exc.status_code, message=str(detail), data=None)

    @app.exception_handler(RequestValidationError)
    async def validation_handler(_request: Request, exc: RequestValidationError):
        return api_response(
            status=422,
            message="Validation error",
            data={"errors": exc.errors()},
        )

    @app.get("/health", tags=["health"])
    def health():
        return api_response(
            status=200,
            message="OK",
            data={"service": settings.app_name, "version": __version__},
        )

    @app.get("/health/ready", tags=["health"])
    def ready():
        db_ok = False
        try:
            from sqlalchemy import text

            db = db_mod.SessionLocal()
            try:
                db.execute(text("SELECT 1"))
                db_ok = True
            finally:
                db.close()
        except Exception as exc:  # noqa: BLE001
            logger.warning("DB readiness failed: %s", exc)

        redis_ok = redis_ping()
        status = 200 if db_ok else 503
        return api_response(
            status=status,
            message="Ready" if db_ok else "Not ready",
            data={"database": db_ok, "redis": redis_ok},
        )

    app.include_router(firms_router)
    app.include_router(tokens_router)
    app.include_router(secrets_router)
    app.include_router(parameters_router)
    return app


app = create_app()
