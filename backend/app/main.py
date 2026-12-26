from time import perf_counter
from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app import __version__
from app.api.analytics import router as analytics
from app.api.decisions import router as decisions
from app.api.routes import router
from app.config import Settings
from app.utils.logging import request_logger


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings()
    logger = request_logger(settings.log_level)
    docs_enabled = settings.environment != "production"
    api = FastAPI(
        title="CommerceIQ API",
        version=__version__,
        docs_url="/api/docs" if docs_enabled else None,
        openapi_url="/api/openapi.json" if docs_enabled else None,
        redoc_url=None,
    )
    api.state.settings = settings
    api.add_middleware(
        CORSMiddleware,
        allow_origins=list(settings.allowed_origins),
        allow_methods=["GET", "POST"],
        allow_headers=["Accept", "Content-Type"],
    )

    @api.middleware("http")
    async def log_request(request: Request, call_next):
        started = perf_counter()
        request_id = uuid4().hex
        try:
            response = await call_next(request)
        except Exception:
            logger.exception("request_failed", extra={"fields": {"request_id": request_id}})
            response = JSONResponse({"detail": "Internal server error."}, status_code=500)

        response.headers["X-Request-ID"] = request_id
        response.headers["Cache-Control"] = "no-store"
        logger.info(
            "request_completed",
            extra={
                "fields": {
                    "request_id": request_id,
                    "method": request.method,
                    "route": getattr(request.scope.get("route"), "path", None),
                    "status": response.status_code,
                    "duration_ms": round(1000 * (perf_counter() - started), 2),
                }
            },
        )
        return response

    api.include_router(router)
    api.include_router(analytics)
    api.include_router(decisions)
    return api


app = create_app()
