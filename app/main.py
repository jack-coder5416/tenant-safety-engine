import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import router
from app.config import get_settings
from app.database import create_tables, engine
from app.inference import SafetyInferenceWorker
from app.observability import observed_request
from app.rate_limit import RequestRateLimiter

logging.basicConfig(level=get_settings().log_level)
LOGGER = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    await create_tables()
    worker = SafetyInferenceWorker()
    app.state.inference_worker = worker
    if get_settings().safety_inference_mode.lower() != "lite":
        worker.analyze(
            "__startup_warmup__",
            {"BLOCK": set(), "REVIEW": set(), "REDACT": set(), "ALLOW": set()},
        )
    try:
        yield
    finally:
        worker.shutdown()
        await engine.dispose()


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=settings.app_name,
        version="0.1.0",
        description="Tenant-aware safety inference API",
        lifespan=lifespan,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.middleware("http")
    async def observe_requests(request: Request, call_next):
        request.state.response_status = "UNKNOWN"
        with observed_request(request):
            response = await call_next(request)
            request.state.response_status = str(response.status_code)
            return response

    app.state.rate_limiter = RequestRateLimiter(
        settings.request_limit_per_minute,
        settings.request_limit_window_seconds,
    )
    app.include_router(router)
    return app


app = create_app()
