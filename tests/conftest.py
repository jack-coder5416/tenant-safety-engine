import os
from collections.abc import AsyncGenerator

import pytest_asyncio
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, create_async_engine

os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///:memory:"
os.environ["SAFETY_INFERENCE_MODE"] = "lite"

from app.base import Base
from app.database import get_db
from app.inference import SafetyInferenceWorker
from app.main import create_app
from app.rate_limit import RequestRateLimiter


@pytest_asyncio.fixture
async def app() -> AsyncGenerator[FastAPI, None]:
    engine: AsyncEngine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)

    async def override_db() -> AsyncGenerator[AsyncSession, None]:
        async with AsyncSession(engine, expire_on_commit=False) as session:
            yield session

    app = create_app()
    app.dependency_overrides[get_db] = override_db
    app.state.inference_worker = SafetyInferenceWorker(max_workers=1)
    app.state.rate_limiter = RequestRateLimiter(limit=100, window_seconds=60)

    try:
        yield app
    finally:
        app.state.inference_worker.shutdown()
        await engine.dispose()


@pytest_asyncio.fixture
async def client(app: FastAPI) -> AsyncGenerator[AsyncClient, None]:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as test_client:
        yield test_client
