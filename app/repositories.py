from datetime import UTC, datetime, timedelta
from uuid import UUID

from sqlalchemy import case, delete, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import ApiKey, BenchmarkCase, SafetyRequest, Tenant, TenantPolicy, TenantUser


class TenantRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def list(self, limit: int, offset: int) -> list[Tenant]:
        statement = select(Tenant).order_by(Tenant.created_at.desc()).limit(limit).offset(offset)
        return list((await self.session.execute(statement)).scalars())

    async def get(self, tenant_id: UUID) -> Tenant | None:
        return await self.session.get(Tenant, tenant_id)

    async def get_by_slug(self, slug: str) -> Tenant | None:
        statement = select(Tenant).where(Tenant.slug == slug)
        result = await self.session.execute(statement)
        return result.scalar_one_or_none()

    async def create(self, tenant: Tenant) -> Tenant:
        self.session.add(tenant)
        await self.session.flush()
        return tenant

    async def update(self, tenant: Tenant) -> Tenant:
        tenant.updated_at = datetime.now(tenant.updated_at.tzinfo)
        await self.session.flush()
        return tenant

    async def deactivate(self, tenant_id: UUID) -> None:
        tenant = await self.get(tenant_id)
        if tenant is not None:
            tenant.is_active = False
            tenant.updated_at = datetime.now(tenant.updated_at.tzinfo)


class BenchmarkCaseRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def list(self, active_only: bool = False) -> list[BenchmarkCase]:
        statement = select(BenchmarkCase).order_by(BenchmarkCase.category, BenchmarkCase.name)
        if active_only:
            statement = statement.where(BenchmarkCase.is_active.is_(True))
        return list((await self.session.execute(statement)).scalars())

    async def get(self, case_id: UUID) -> BenchmarkCase | None:
        return await self.session.get(BenchmarkCase, case_id)

    async def get_by_name(self, name: str) -> BenchmarkCase | None:
        statement = select(BenchmarkCase).where(BenchmarkCase.name == name)
        return (await self.session.execute(statement)).scalar_one_or_none()

    async def create(self, case: BenchmarkCase) -> BenchmarkCase:
        self.session.add(case)
        await self.session.flush()
        return case

    async def update(self, case: BenchmarkCase) -> BenchmarkCase:
        case.updated_at = datetime.now(case.updated_at.tzinfo)
        await self.session.flush()
        return case

    async def delete(self, case: BenchmarkCase) -> None:
        await self.session.delete(case)
        await self.session.flush()


class TenantUserRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def list_for_tenant(self, tenant_id: UUID) -> list[TenantUser]:
        statement = (
            select(TenantUser)
            .where(TenantUser.tenant_id == tenant_id)
            .order_by(TenantUser.created_at.desc())
        )
        return list((await self.session.execute(statement)).scalars())

    async def get_by_credentials(self, tenant_id: UUID, username: str) -> TenantUser | None:
        statement = select(TenantUser).where(
            TenantUser.tenant_id == tenant_id,
            TenantUser.username == username,
            TenantUser.is_active.is_(True),
        )
        return (await self.session.execute(statement)).scalar_one_or_none()

    async def get_by_username(self, username: str) -> TenantUser | None:
        statement = select(TenantUser).where(
            TenantUser.username == username,
            TenantUser.is_active.is_(True),
        )
        return (await self.session.execute(statement)).scalar_one_or_none()

    async def get_tenant_username(self, tenant_id: UUID, username: str) -> TenantUser | None:
        statement = select(TenantUser).where(
            TenantUser.tenant_id == tenant_id,
            TenantUser.username == username,
        )
        return (await self.session.execute(statement)).scalar_one_or_none()

    async def create(self, user: TenantUser) -> TenantUser:
        self.session.add(user)
        await self.session.flush()
        return user


class ApiKeyRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_active(self, key_id: str) -> ApiKey | None:
        statement = select(ApiKey).where(ApiKey.key_id == key_id, ApiKey.is_active.is_(True))
        result = await self.session.execute(statement)
        return result.scalar_one_or_none()

    async def get_for_tenant(self, tenant_id: UUID, key_id: str) -> ApiKey | None:
        statement = select(ApiKey).where(
            ApiKey.tenant_id == tenant_id,
            ApiKey.key_id == key_id,
            ApiKey.is_active.is_(True),
        )
        result = await self.session.execute(statement)
        return result.scalar_one_or_none()

    async def get_for_tenant_any_status(self, tenant_id: UUID, key_id: str) -> ApiKey | None:
        statement = select(ApiKey).where(ApiKey.tenant_id == tenant_id, ApiKey.key_id == key_id)
        result = await self.session.execute(statement)
        return result.scalar_one_or_none()

    async def list_for_tenant(self, tenant_id: UUID) -> list[ApiKey]:
        statement = select(ApiKey).where(ApiKey.tenant_id == tenant_id).order_by(ApiKey.created_at.desc())
        return list((await self.session.execute(statement)).scalars())

    async def create(self, api_key: ApiKey) -> ApiKey:
        self.session.add(api_key)
        await self.session.flush()
        return api_key

    async def revoke(self, key_id: str) -> None:
        statement = delete(ApiKey).where(ApiKey.key_id == key_id)
        await self.session.execute(statement)

    async def touch_last_used(self, api_key: ApiKey) -> None:
        api_key.last_used_at = datetime.now(api_key.last_used_at.tzinfo if api_key.last_used_at else None)
        await self.session.flush()


class PolicyRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_active(self, tenant_id: UUID, api_key_id: UUID | None = None) -> TenantPolicy | None:
        statement = select(TenantPolicy).where(
            TenantPolicy.tenant_id == tenant_id,
            TenantPolicy.api_key_id == api_key_id,
            TenantPolicy.is_active.is_(True),
        ).order_by(TenantPolicy.version.desc())
        result = await self.session.execute(statement)
        return result.scalar_one_or_none()

    async def create(self, policy: TenantPolicy) -> TenantPolicy:
        self.session.add(policy)
        await self.session.flush()
        return policy

    async def activate(self, tenant_id: UUID, api_key_id: UUID | None, policy: TenantPolicy) -> TenantPolicy:
        statement = select(TenantPolicy).where(
            TenantPolicy.tenant_id == tenant_id,
            TenantPolicy.api_key_id == api_key_id,
            TenantPolicy.is_active.is_(True),
        )
        result = await self.session.execute(statement)
        for existing in result.scalars().all():
            existing.is_active = False
        policy.is_active = True
        policy.version = await self._next_version(tenant_id, api_key_id)
        self.session.add(policy)
        await self.session.flush()
        return policy

    async def _next_version(self, tenant_id: UUID, api_key_id: UUID | None) -> int:
        statement = select(func.max(TenantPolicy.version)).where(
            TenantPolicy.tenant_id == tenant_id,
            TenantPolicy.api_key_id == api_key_id,
        )
        result = await self.session.execute(statement)
        return int(result.scalar() or 0) + 1


class RequestRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, request: SafetyRequest) -> SafetyRequest:
        self.session.add(request)
        await self.session.flush()
        return request

    async def list_for_tenant(
        self, tenant_id: UUID, limit: int, offset: int
    ) -> list[SafetyRequest]:
        statement = (
            select(SafetyRequest)
            .where(SafetyRequest.tenant_id == tenant_id)
            .order_by(SafetyRequest.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        return list((await self.session.execute(statement)).scalars())

    async def summary(self, tenant_id: UUID) -> dict[str, float | int]:
        window_start = datetime.now(UTC) - timedelta(hours=24)
        statement = select(
            func.count(SafetyRequest.id),
            func.count(case((SafetyRequest.decision == "ALLOW", 1))),
            func.count(case((SafetyRequest.decision == "REVIEW", 1))),
            func.count(case((SafetyRequest.decision == "REDACT", 1))),
            func.count(case((SafetyRequest.decision == "BLOCK", 1))),
            func.count(case((SafetyRequest.status == "ERROR", 1))),
            func.avg(SafetyRequest.latency_ms),
            func.avg(SafetyRequest.risk_score),
            func.count(SafetyRequest.id).filter(SafetyRequest.created_at >= window_start),
        ).where(SafetyRequest.tenant_id == tenant_id)
        result = await self.session.execute(statement)
        total, allowed, review, redact, blocked, errors, latency, risk, last_24 = result.one()
        return {
            "total_requests": int(total or 0),
            "allowed": int(allowed or 0),
            "review": int(review or 0),
            "redact": int(redact or 0),
            "blocked": int(blocked or 0),
            "error_rate": round((float(errors or 0) / int(total or 1)) * 100, 2),
            "average_latency_ms": round(float(latency or 0), 2),
            "average_risk_score": round(float(risk or 0), 4),
            "last_24_hours": int(last_24 or 0),
        }

    async def get(self, request_id: UUID) -> SafetyRequest | None:
        return await self.session.get(SafetyRequest, request_id)

    async def rollback_on_integrity_error(self, error: IntegrityError) -> None:
        await self.session.rollback()
