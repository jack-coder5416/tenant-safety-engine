import hmac
from datetime import UTC, datetime
from uuid import UUID, uuid4

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError

from config.policies import POLICY as DEFAULT_POLICY
from app.models import ApiKey, BenchmarkCase, SafetyRequest, Tenant, TenantPolicy, TenantUser
from app.repositories import ApiKeyRepository, BenchmarkCaseRepository, PolicyRepository, RequestRepository, TenantRepository, TenantUserRepository
from app.security import expires_in, generate_api_key, hash_password, verify_api_key, verify_password


class TenantService:
    def __init__(self, session: AsyncSession):
        self.repository = TenantRepository(session)

    async def list(self, limit: int, offset: int) -> list[Tenant]:
        return await self.repository.list(limit, offset)

    async def get(self, tenant_id: UUID) -> Tenant | None:
        return await self.repository.get(tenant_id)

    async def create(self, values: object, created_by: str) -> Tenant:
        tenant = Tenant(
            name=values.name,
            slug=values.slug,
            description=values.description,
            created_by=created_by,
        )
        existing = await self.repository.get_by_slug(tenant.slug)
        if existing is not None:
            raise ValueError("A tenant with this slug already exists")
        return await self.repository.create(tenant)

    async def update(self, tenant_id: UUID, values: object) -> Tenant | None:
        tenant = await self.repository.get(tenant_id)
        if tenant is None:
            return None
        if values.name is not None:
            tenant.name = values.name
        if values.slug is not None and values.slug != tenant.slug:
            existing = await self.repository.get_by_slug(values.slug)
            if existing is not None:
                raise ValueError("A tenant with this slug already exists")
            tenant.slug = values.slug
        if values.description is not None:
            tenant.description = values.description
        if values.is_active is not None:
            tenant.is_active = values.is_active
        return await self.repository.update(tenant)

    async def deactivate(self, tenant_id: UUID) -> bool:
        tenant = await self.repository.get(tenant_id)
        if tenant is None:
            return False
        await self.repository.deactivate(tenant_id)
        return True


class BenchmarkCaseService:
    def __init__(self, session: AsyncSession):
        self.repository = BenchmarkCaseRepository(session)

    async def list(self, active_only: bool = False) -> list[BenchmarkCase]:
        return await self.repository.list(active_only)

    async def create(self, values: object) -> BenchmarkCase:
        name = values.name.strip()
        existing = await self.repository.get_by_name(name)
        if existing is not None:
            raise ValueError("A benchmark case with this name already exists")
        case = BenchmarkCase(
            name=name,
            prompt=values.prompt.strip(),
            category=values.category,
            expected_decision=values.expected_decision,
            source=values.source.strip(),
            is_active=values.is_active,
        )
        return await self.repository.create(case)

    async def update(self, case_id: UUID, values: object) -> BenchmarkCase | None:
        case = await self.repository.get(case_id)
        if case is None:
            return None
        if values.name is not None:
            name = values.name.strip()
            existing = await self.repository.get_by_name(name)
            if existing is not None and existing.id != case.id:
                raise ValueError("A benchmark case with this name already exists")
            case.name = name
        if values.prompt is not None:
            case.prompt = values.prompt.strip()
        if values.category is not None:
            case.category = values.category
        if values.expected_decision is not None:
            case.expected_decision = values.expected_decision
        if values.source is not None:
            case.source = values.source.strip()
        if values.is_active is not None:
            case.is_active = values.is_active
        return await self.repository.update(case)

    async def delete(self, case_id: UUID) -> bool:
        case = await self.repository.get(case_id)
        if case is None:
            return False
        await self.repository.delete(case)
        return True

    async def seed_defaults(self) -> int:
        from config.benchmark_cases import BENCHMARK_CASES

        created = 0
        for index, item in enumerate(BENCHMARK_CASES, start=1):
            name = f"Built-in {item['category']} {index:02d}"
            if await self.repository.get_by_name(name) is None:
                await self.repository.create(
                    BenchmarkCase(
                        name=name,
                        prompt=item["prompt"],
                        category=item["category"],
                        expected_decision=item["expected"],
                        source="built-in",
                        is_active=True,
                    )
                )
                created += 1
        return created


class TenantUserService:
    def __init__(self, session: AsyncSession):
        self.repository = TenantUserRepository(session)

    async def list(self, tenant_id: UUID) -> list[TenantUser]:
        return await self.repository.list_for_tenant(tenant_id)

    async def create(
        self,
        tenant_id: UUID,
        values: object,
        api_key_id: UUID | None = None,
    ) -> TenantUser:
        username = values.username.strip()
        if not username:
            raise ValueError("Username is required")
        existing = await self.repository.get_by_username(username)
        if existing is not None:
            raise ValueError(f"Username '{username}' is already in use")
        user = TenantUser(
            tenant_id=tenant_id,
            api_key_id=api_key_id,
            username=username,
            password_hash=hash_password(values.password),
            display_name=values.display_name,
            role=values.role,
        )
        try:
            return await self.repository.create(user)
        except IntegrityError as error:
            await self.repository.session.rollback()
            raise ValueError(f"Username '{username}' is already in use") from error

    async def authenticate(self, username: str, password: str) -> tuple[TenantUser, ApiKey] | None:
        user = await self.repository.get_by_username(username)
        if user is None or not verify_password(password, user.password_hash):
            return None
        if user.api_key_id is None:
            statement = await self.repository.session.execute(
                select(ApiKey).where(
                    ApiKey.tenant_id == user.tenant_id,
                    ApiKey.is_active.is_(True),
                ).order_by(ApiKey.created_at.desc())
            )
            api_key = statement.scalars().first()
        else:
            api_key = await self.repository.session.get(ApiKey, user.api_key_id)
        if api_key is None or not api_key.is_active:
            return None
        if api_key.expires_at is not None:
            expires_at = api_key.expires_at
            if expires_at.tzinfo is None:
                expires_at = expires_at.replace(tzinfo=UTC)
            if expires_at <= datetime.now(UTC):
                return None
        tenant = await self.repository.session.get(Tenant, user.tenant_id)
        if tenant is None or not tenant.is_active:
            return None
        return user, api_key

    async def add_member(
        self,
        tenant_id: UUID,
        api_key_id: UUID,
        values: object,
    ) -> TenantUser:
        return await self.create(tenant_id, values, api_key_id=api_key_id)

class ApiKeyService:
    def __init__(self, session: AsyncSession):
        self.repository = ApiKeyRepository(session)

    async def create(self, tenant_id: UUID, values: object, created_by: str) -> tuple[ApiKey, str]:
        raw_key, key_hash = generate_api_key()
        api_key = ApiKey(
            tenant_id=tenant_id,
            key_id=raw_key.split("_", 1)[-1][:64],
            key_hash=key_hash,
            name=values.name,
            expires_at=expires_in(values.ttl_days),
            created_by=created_by,
        )
        await self.repository.create(api_key)
        await PolicyRepository(self.repository.session).activate(
            tenant_id,
            api_key.id,
            TenantPolicy(
                tenant_id=tenant_id,
                api_key_id=api_key.id,
                version=0,
                block_categories=sorted(DEFAULT_POLICY["BLOCK"]),
                review_categories=sorted(DEFAULT_POLICY["REVIEW"]),
                redact_categories=sorted(DEFAULT_POLICY["REDACT"]),
                allowed_categories=[],
                created_by=created_by,
            ),
        )
        return api_key, raw_key

    async def list(self, tenant_id: UUID) -> list[ApiKey]:
        return await self.repository.list_for_tenant(tenant_id)

    async def get_for_tenant_any_status(self, tenant_id: UUID, key_id: str) -> ApiKey | None:
        return await self.repository.get_for_tenant_any_status(tenant_id, key_id)

    async def rotate(self, tenant_id: UUID, key_id: str, created_by: str) -> tuple[ApiKey, str] | None:
        current = await self.repository.get_for_tenant(tenant_id, key_id)
        if current is None:
            return None
        raw_key, key_hash = generate_api_key()
        current.is_active = False
        current.revoked_at = datetime.now(UTC)
        replacement = ApiKey(
            tenant_id=tenant_id,
            key_id=raw_key.split("_", 1)[-1][:64],
            key_hash=key_hash,
            name=current.name,
            expires_at=expires_in(365),
            created_by=created_by,
        )
        await self.repository.create(replacement)
        policy_repository = PolicyRepository(self.repository.session)
        active_policy = await policy_repository.get_active(tenant_id, current.id)
        if active_policy is None:
            active_policy = await policy_repository.get_active(tenant_id)
        if active_policy is not None:
            await policy_repository.activate(
                tenant_id,
                replacement.id,
                TenantPolicy(
                    tenant_id=tenant_id,
                    api_key_id=replacement.id,
                    version=0,
                    block_categories=list(active_policy.block_categories),
                    review_categories=list(active_policy.review_categories),
                    redact_categories=list(active_policy.redact_categories),
                    allowed_categories=list(active_policy.allowed_categories),
                    created_by=created_by,
                ),
            )
        return replacement, raw_key

    async def revoke(self, tenant_id: UUID, key_id: str) -> bool:
        current = await self.repository.get_for_tenant(tenant_id, key_id)
        if current is None:
            return False
        current.is_active = False
        current.revoked_at = datetime.now(UTC)
        return True

    async def authenticate(self, raw_key: str) -> ApiKey | None:
        key_id = raw_key.split("_", 1)[-1][:64]
        api_key = await self.repository.get_active(key_id)
        if api_key is None or not verify_api_key(raw_key, api_key.key_hash):
            return None
        expires_at = api_key.expires_at
        if expires_at is not None:
            if expires_at.tzinfo is None:
                expires_at = expires_at.replace(tzinfo=UTC)
            if expires_at <= datetime.now(UTC):
                return None
        await self.repository.touch_last_used(api_key)
        return api_key


class PolicyService:
    def __init__(self, session: AsyncSession):
        self.repository = PolicyRepository(session)

    async def get(self, tenant_id: UUID, api_key_id: UUID | None = None) -> TenantPolicy | None:
        return await self.repository.get_active(tenant_id, api_key_id)

    async def update(self, tenant_id: UUID, values: object, created_by: str, api_key_id: UUID | None = None) -> TenantPolicy:
        policy = TenantPolicy(
            tenant_id=tenant_id,
            api_key_id=api_key_id,
            version=0,
            block_categories=values.block_categories,
            review_categories=values.review_categories,
            redact_categories=values.redact_categories,
            allowed_categories=values.allowed_categories,
            created_by=created_by,
        )
        return await self.repository.activate(tenant_id, api_key_id, policy)


class RequestService:
    def __init__(self, session: AsyncSession):
        self.repository = RequestRepository(session)

    async def record(self, tenant_id: UUID, api_key_id: UUID, values: object, **metadata: object) -> SafetyRequest:
        request = SafetyRequest(
            tenant_id=tenant_id,
            api_key_id=api_key_id,
            correlation_id=metadata.pop("correlation_id", str(uuid4())),
            prompt_length=len(values.prompt),
            decision=metadata.pop("decision", "ERROR"),
            risk_score=float(metadata.pop("risk_score", 0)),
            policy_version=int(metadata.pop("policy_version", 0)),
            latency_ms=float(metadata.pop("latency_ms", 0)),
            status=metadata.pop("status", "ERROR"),
            error_code=metadata.pop("error_code", None),
            request_metadata=dict(metadata),
        )
        return await self.repository.create(request)

    async def list(self, tenant_id: UUID, limit: int, offset: int) -> list[SafetyRequest]:
        return await self.repository.list_for_tenant(tenant_id, limit, offset)

    async def summary(self, tenant_id: UUID) -> dict[str, float | int]:
        return await self.repository.summary(tenant_id)


class AdminService:
    def __init__(self, session: AsyncSession):
        self.repository = TenantRepository(session)

    async def authenticate(self, username: str, password: str) -> bool:
        from app.config import get_settings

        settings = get_settings()
        return hmac.compare_digest(username, settings.admin_username) and hmac.compare_digest(
            password, settings.admin_password
        )

    async def tenant_exists(self, tenant_id: UUID) -> bool:
        return await self.repository.get(tenant_id) is not None
