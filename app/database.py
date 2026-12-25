from collections.abc import AsyncGenerator
import os
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, create_async_engine

from app.base import Base
from app.config import get_settings

settings = get_settings()
database_url = (
    os.getenv("POSTGRES_URL")
    or os.getenv("POSTGRES_PRISMA_URL")
    or os.getenv("DATABASE_URL")
    or ("sqlite+aiosqlite:///:memory:" if os.getenv("VERCEL") else settings.database_url)
)
if database_url.startswith("postgres://"):
    database_url = database_url.replace("postgres://", "postgresql+asyncpg://", 1)
elif database_url.startswith("postgresql://"):
    database_url = database_url.replace("postgresql://", "postgresql+asyncpg://", 1)

connect_args: dict[str, object] = {}
if "+asyncpg://" in database_url:
    parsed = urlsplit(database_url.replace("postgresql+asyncpg://", "postgresql://", 1))
    query = [(key, value) for key, value in parse_qsl(parsed.query) if key not in {"sslmode", "pgbouncer"}]
    database_url = urlunsplit(
        (
            "postgresql+asyncpg",
            parsed.netloc,
            parsed.path,
            urlencode(query),
            parsed.fragment,
        )
    )
    connect_args["ssl"] = "require"

engine: AsyncEngine = create_async_engine(
    database_url,
    future=True,
    pool_pre_ping=True,
    pool_recycle=1800,
    connect_args=connect_args,
)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSession(engine, expire_on_commit=False) as session:
        yield session


async def create_tables() -> None:
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
