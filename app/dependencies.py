import base64

from fastapi import Depends, Header, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import ApiKey, Tenant
from app.rate_limit import RequestRateLimiter
from app.services import AdminService, ApiKeyService, TenantUserService


class TenantContext:
    def __init__(self, tenant: Tenant, api_key: ApiKey):
        self.tenant = tenant
        self.api_key = api_key


async def require_admin(
    authorization: str | None = Header(default=None),
    session: AsyncSession = Depends(get_db),
) -> tuple[str, str]:
    if authorization is None or not authorization.startswith("Basic "):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Admin authentication required")

    encoded_credentials = authorization.removeprefix("Basic ")
    try:
        username, password = base64.b64decode(encoded_credentials).decode("utf-8").split(":", 1)
    except (ValueError, UnicodeDecodeError):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid admin credentials") from None

    service = AdminService(session)
    if not await service.authenticate(username, password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid admin credentials")
    return username, password


async def authenticate_api_key(
    request: Request,
    api_key: str | None = Header(default=None, alias="X-API-Key"),
    authorization: str | None = Header(default=None),
    session: AsyncSession = Depends(get_db),
) -> TenantContext:
    authenticated_key = None
    tenant = None
    if api_key:
        authenticated_key = await ApiKeyService(session).authenticate(api_key)
        if authenticated_key is None:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or inactive API key")
        tenant = await session.get(Tenant, authenticated_key.tenant_id)
    elif authorization and authorization.startswith("Basic "):
        encoded_credentials = authorization.removeprefix("Basic ")
        try:
            username, password = base64.b64decode(encoded_credentials).decode("utf-8").split(":", 1)
        except (ValueError, UnicodeDecodeError):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid tenant credentials")
        authenticated = await TenantUserService(session).authenticate(username, password)
        if authenticated is None:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid tenant credentials")
        _, authenticated_key = authenticated
        tenant = await session.get(Tenant, authenticated_key.tenant_id)
    else:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="API key or tenant credentials are required")

    if tenant is None or not tenant.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Tenant is unavailable")

    limiter: RequestRateLimiter = request.app.state.rate_limiter
    allowed, remaining = limiter.check(authenticated_key.key_id)
    if not allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Request rate limit exceeded",
            headers={"Retry-After": str(limiter.window_seconds)},
        )
    request.state.rate_limit_remaining = remaining

    await session.commit()
    return TenantContext(tenant, authenticated_key)


async def get_tenant_context(
    context: TenantContext = Depends(authenticate_api_key),
) -> TenantContext:
    return context
