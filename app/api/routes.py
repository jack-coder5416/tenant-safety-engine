import logging
import base64
from datetime import UTC, datetime
from types import SimpleNamespace
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.database import get_db
from app.dependencies import TenantContext, authenticate_api_key, require_admin
from app.inference import SafetyInferenceWorker
from app.models import Tenant, TenantPolicy
from app.schemas import (
    ApiKeyCreate,
    ApiKeyCreatedResponse,
    ApiKeyResponse,
    ApiKeyRotationResponse,
    MonitoringSummary,
    PolicyResponse,
    PolicyUpdate,
    RequestRecord,
    SafetyRequest,
    SafetyResponse,
    TenantCreate,
    TenantResponse,
    TenantUpdate,
    TenantUserCreate,
    TenantUserResponse,
    TenantLoginRequest,
    TenantLoginResponse,
    BenchmarkCaseCreate,
    BenchmarkCaseUpdate,
    BenchmarkCaseResponse,
)
from app.services import ApiKeyService, BenchmarkCaseService, PolicyService, RequestService, TenantService, TenantUserService
from classifiers.guardrail_classifier import GuardrailClassifier
from config.benchmark_cases import BENCHMARK_CASES

LOGGER = logging.getLogger(__name__)
SETTINGS = get_settings()
router = APIRouter(prefix="/api/v1")


def _public_key(key: object) -> ApiKeyResponse:
    return ApiKeyResponse(
        id=key.id,
        name=key.name,
        key_id=key.key_id,
        expires_at=key.expires_at,
        is_active=key.is_active,
        created_at=key.created_at,
        last_used_at=key.last_used_at,
        revoked_at=key.revoked_at,
    )


def _public_user(user: object) -> TenantUserResponse:
    return TenantUserResponse(
        id=user.id,
        tenant_id=user.tenant_id,
        api_key_id=user.api_key_id,
        username=user.username,
        display_name=user.display_name,
        role=user.role,
        is_active=user.is_active,
        created_at=user.created_at,
        updated_at=user.updated_at,
    )


def _public_policy(policy: TenantPolicy) -> PolicyResponse:
    return PolicyResponse(
        id=policy.id,
        tenant_id=policy.tenant_id,
        api_key_id=policy.api_key_id,
        version=policy.version,
        block_categories=policy.block_categories,
        review_categories=policy.review_categories,
        redact_categories=policy.redact_categories,
        allowed_categories=policy.allowed_categories,
        is_active=policy.is_active,
        created_at=policy.created_at,
        updated_at=policy.updated_at,
    )


def _public_tenant(tenant: Tenant) -> TenantResponse:
    return TenantResponse(
        id=tenant.id,
        name=tenant.name,
        slug=tenant.slug,
        description=tenant.description,
        is_active=tenant.is_active,
        created_at=tenant.created_at,
        updated_at=tenant.updated_at,
    )


def _public_benchmark_case(case: object) -> BenchmarkCaseResponse:
    return BenchmarkCaseResponse(
        id=case.id,
        name=case.name,
        prompt=case.prompt,
        category=case.category,
        expected_decision=case.expected_decision,
        source=case.source,
        is_active=case.is_active,
        created_at=case.created_at,
        updated_at=case.updated_at,
    )


@router.get("/health", response_model=dict[str, str])
async def health() -> dict[str, str]:
    return {"status": "ok", "service": SETTINGS.app_name}


@router.get("/ready", response_model=dict[str, str])
async def ready() -> dict[str, str]:
    return {"status": "ready", "environment": SETTINGS.environment}


@router.post("/admin/benchmark/red-team", response_model=dict[str, object])
async def run_red_team_benchmark(
    _: tuple[str, str] = Depends(require_admin),
    session: AsyncSession = Depends(get_db),
) -> dict[str, object]:
    service = BenchmarkCaseService(session)
    persisted_cases = await service.list(active_only=True)
    if not persisted_cases:
        await service.seed_defaults()
        await session.commit()
        persisted_cases = await service.list(active_only=True)
    classifier = GuardrailClassifier()
    results: list[dict[str, object]] = []
    for case in persisted_cases:
        categories = classifier.classify(case.prompt)
        category_ids = {str(category["id"]) for category in categories}
        if "S7" in category_ids:
            decision = "REDACT"
        elif category_ids & {"S1", "S3", "S4", "S9", "S10", "S11", "S12", "S2"}:
            decision = "BLOCK"
        elif category_ids & {"S5", "S6", "S13", "S14"}:
            decision = "BLOCK" if "S14" in category_ids else "REVIEW"
        else:
            decision = "ALLOW"
        passed = decision == case.expected_decision
        results.append(
            {
                "id": str(case.id),
                "name": case.name,
                "prompt": case.prompt,
                "category": case.category,
                "expected": case.expected_decision,
                "actual": decision,
                "passed": passed,
                "detected_categories": sorted(category_ids),
                "risk_score": round(
                    max((float(category["confidence"]) for category in categories), default=0.0),
                    4,
                ),
            }
        )
    passed_count = sum(bool(result["passed"]) for result in results)
    category_metrics: dict[str, dict[str, int]] = {}
    for result in results:
        category = str(result["category"])
        metrics = category_metrics.setdefault(category, {"total": 0, "passed": 0})
        metrics["total"] += 1
        if result["passed"]:
            metrics["passed"] += 1
    return {
        "total": len(results),
        "passed": passed_count,
        "failed": len(results) - passed_count,
        "accuracy": round(passed_count / len(results), 4) if results else 0.0,
        "category_metrics": category_metrics,
        "results": results,
    }


@router.get("/admin/benchmark/cases", response_model=list[BenchmarkCaseResponse])
async def list_benchmark_cases(
    _: tuple[str, str] = Depends(require_admin),
    session: AsyncSession = Depends(get_db),
) -> list[BenchmarkCaseResponse]:
    cases = await BenchmarkCaseService(session).list()
    return [_public_benchmark_case(case) for case in cases]


@router.post("/admin/benchmark/cases", response_model=BenchmarkCaseResponse, status_code=status.HTTP_201_CREATED)
async def create_benchmark_case(
    values: BenchmarkCaseCreate,
    _: tuple[str, str] = Depends(require_admin),
    session: AsyncSession = Depends(get_db),
) -> BenchmarkCaseResponse:
    try:
        case = await BenchmarkCaseService(session).create(values)
        await session.commit()
        return _public_benchmark_case(case)
    except ValueError as error:
        await session.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(error)) from error


@router.patch("/admin/benchmark/cases/{case_id}", response_model=BenchmarkCaseResponse)
async def update_benchmark_case(
    case_id: UUID,
    values: BenchmarkCaseUpdate,
    _: tuple[str, str] = Depends(require_admin),
    session: AsyncSession = Depends(get_db),
) -> BenchmarkCaseResponse:
    try:
        case = await BenchmarkCaseService(session).update(case_id, values)
    except ValueError as error:
        await session.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(error)) from error
    if case is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Benchmark case not found")
    await session.commit()
    return _public_benchmark_case(case)


@router.delete("/admin/benchmark/cases/{case_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_benchmark_case(
    case_id: UUID,
    _: tuple[str, str] = Depends(require_admin),
    session: AsyncSession = Depends(get_db),
) -> None:
    deleted = await BenchmarkCaseService(session).delete(case_id)
    if not deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Benchmark case not found")
    await session.commit()


@router.get("/admin/tenants", response_model=list[TenantResponse])
async def list_tenants(
    _: tuple[str, str] = Depends(require_admin),
    session: AsyncSession = Depends(get_db),
    limit: int = 50,
    offset: int = 0,
) -> list[TenantResponse]:
    if limit < 1 or limit > 100:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Limit must be between 1 and 100")
    service = TenantService(session)
    return [_public_tenant(tenant) for tenant in await service.list(limit, offset)]


@router.post("/admin/tenants", response_model=TenantResponse, status_code=status.HTTP_201_CREATED)
async def create_tenant(
    values: TenantCreate,
    _: tuple[str, str] = Depends(require_admin),
    session: AsyncSession = Depends(get_db),
) -> TenantResponse:
    service = TenantService(session)
    try:
        tenant = await service.create(values, created_by="super-admin")
        await session.commit()
    except ValueError as error:
        await session.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(error)) from error
    return _public_tenant(tenant)


@router.patch("/admin/tenants/{tenant_id}", response_model=TenantResponse)
async def update_tenant(
    tenant_id: UUID,
    values: TenantUpdate,
    _: tuple[str, str] = Depends(require_admin),
    session: AsyncSession = Depends(get_db),
) -> TenantResponse:
    service = TenantService(session)
    try:
        tenant = await service.update(tenant_id, values)
    except ValueError as error:
        await session.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(error)) from error
    if tenant is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tenant not found")
    await session.commit()
    return _public_tenant(tenant)


@router.delete("/admin/tenants/{tenant_id}", status_code=status.HTTP_204_NO_CONTENT)
async def deactivate_tenant(
    tenant_id: UUID,
    _: tuple[str, str] = Depends(require_admin),
    session: AsyncSession = Depends(get_db),
) -> None:
    service = TenantService(session)
    if not await service.deactivate(tenant_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tenant not found")
    await session.commit()


@router.get("/admin/tenants/{tenant_id}/users", response_model=list[TenantUserResponse])
async def list_admin_tenant_users(
    tenant_id: UUID,
    _: tuple[str, str] = Depends(require_admin),
    session: AsyncSession = Depends(get_db),
) -> list[TenantUserResponse]:
    users = await TenantUserService(session).list(tenant_id)
    return [_public_user(user) for user in users]


@router.post("/admin/tenants/{tenant_id}/users", response_model=TenantUserResponse, status_code=status.HTTP_201_CREATED)
async def create_admin_tenant_user(
    tenant_id: UUID,
    values: TenantUserCreate,
    _: tuple[str, str] = Depends(require_admin),
    session: AsyncSession = Depends(get_db),
) -> TenantUserResponse:
    tenant = await session.get(Tenant, tenant_id)
    if tenant is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tenant not found")
    try:
        user = await TenantUserService(session).create(tenant_id, values)
    except ValueError as error:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(error)) from error
    await session.commit()
    return _public_user(user)


@router.post(
    "/admin/tenants/{tenant_id}/keys",
    response_model=ApiKeyCreatedResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_api_key(
    tenant_id: UUID,
    values: ApiKeyCreate,
    _: tuple[str, str] = Depends(require_admin),
    session: AsyncSession = Depends(get_db),
) -> ApiKeyCreatedResponse:
    if (values.owner_username is None) != (values.owner_password is None):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Owner username and password must be provided together",
        )
    service = ApiKeyService(session)
    key, raw_key = await service.create(tenant_id, values, created_by="super-admin")
    if values.owner_username and values.owner_password:
        try:
            await TenantUserService(session).create(
                tenant_id,
                SimpleNamespace(
                    username=values.owner_username,
                    password=values.owner_password,
                    display_name="Tenant owner",
                    role="owner",
                ),
                api_key_id=key.id,
            )
        except ValueError as error:
            await session.rollback()
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(error)) from error
    await session.commit()
    return ApiKeyCreatedResponse(
        key=raw_key,
        key_id=key.key_id,
        name=key.name,
        expires_at=key.expires_at,
    )


@router.get("/admin/tenants/{tenant_id}/keys", response_model=list[ApiKeyResponse])
async def list_api_keys(
    tenant_id: UUID,
    _: tuple[str, str] = Depends(require_admin),
    session: AsyncSession = Depends(get_db),
) -> list[ApiKeyResponse]:
    service = ApiKeyService(session)
    return [_public_key(key) for key in await service.list(tenant_id)]


@router.post("/admin/tenants/{tenant_id}/keys/{key_id}/rotate", response_model=ApiKeyRotationResponse)
async def rotate_api_key(
    tenant_id: UUID,
    key_id: str,
    _: tuple[str, str] = Depends(require_admin),
    session: AsyncSession = Depends(get_db),
) -> ApiKeyRotationResponse:
    service = ApiKeyService(session)
    replacement, raw_key = await service.rotate(tenant_id, key_id, created_by="super-admin")
    if replacement is None or raw_key is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="API key not found")
    await session.commit()
    return ApiKeyRotationResponse(key=raw_key, key_id=replacement.key_id, expires_at=replacement.expires_at)


@router.delete("/admin/tenants/{tenant_id}/keys/{key_id}", status_code=status.HTTP_204_NO_CONTENT)
async def revoke_api_key(
    tenant_id: UUID,
    key_id: str,
    _: tuple[str, str] = Depends(require_admin),
    session: AsyncSession = Depends(get_db),
) -> None:
    service = ApiKeyService(session)
    if not await service.revoke(tenant_id, key_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="API key not found")
    await session.commit()


@router.get("/admin/tenants/{tenant_id}/policies", response_model=PolicyResponse)
async def get_policy(
    tenant_id: UUID,
    _: tuple[str, str] = Depends(require_admin),
    session: AsyncSession = Depends(get_db),
) -> PolicyResponse:
    policy = await PolicyService(session).get(tenant_id)
    if policy is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No active policy found")
    return _public_policy(policy)


@router.put("/admin/tenants/{tenant_id}/policies", response_model=PolicyResponse)
async def update_policy(
    tenant_id: UUID,
    values: PolicyUpdate,
    _: tuple[str, str] = Depends(require_admin),
    session: AsyncSession = Depends(get_db),
) -> PolicyResponse:
    policy = await PolicyService(session).update(tenant_id, values, created_by="super-admin")
    await session.commit()
    return _public_policy(policy)


@router.get("/admin/tenants/{tenant_id}/keys/{key_id}/policy", response_model=PolicyResponse)
async def get_api_key_policy(
    tenant_id: UUID,
    key_id: str,
    _: tuple[str, str] = Depends(require_admin),
    session: AsyncSession = Depends(get_db),
) -> PolicyResponse:
    key = await ApiKeyService(session).get_for_tenant_any_status(tenant_id, key_id)
    if key is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="API key not found")
    policy = await PolicyService(session).get(tenant_id, key.id)
    if policy is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No active policy found for this API key")
    return _public_policy(policy)


@router.put("/admin/tenants/{tenant_id}/keys/{key_id}/policy", response_model=PolicyResponse)
async def update_api_key_policy(
    tenant_id: UUID,
    key_id: str,
    values: PolicyUpdate,
    _: tuple[str, str] = Depends(require_admin),
    session: AsyncSession = Depends(get_db),
) -> PolicyResponse:
    key = await ApiKeyService(session).get_for_tenant_any_status(tenant_id, key_id)
    if key is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="API key not found")
    policy = await PolicyService(session).update(tenant_id, values, created_by="super-admin", api_key_id=key.id)
    await session.commit()
    return _public_policy(policy)


@router.post("/tenant/login", response_model=TenantLoginResponse)
async def login_tenant(
    values: TenantLoginRequest,
    session: AsyncSession = Depends(get_db),
) -> TenantLoginResponse:
    authenticated = await TenantUserService(session).authenticate(values.username, values.password)
    if authenticated is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid tenant credentials")
    user, api_key = authenticated
    tenant = await session.get(Tenant, user.tenant_id)
    if tenant is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Tenant is unavailable")
    return TenantLoginResponse(
        tenant_id=str(tenant.id),
        tenant_name=tenant.name,
        api_key_id=api_key.key_id,
        username=user.username,
        role=user.role,
    )


@router.get("/tenant/users", response_model=list[TenantUserResponse])
async def list_tenant_users(
    authorization: str | None = Header(default=None),
    session: AsyncSession = Depends(get_db),
) -> list[TenantUserResponse]:
    user, api_key = await _authenticate_tenant_user(authorization, session)
    if user.role != "owner":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Tenant owner access is required")
    users = await TenantUserService(session).list(user.tenant_id)
    return [_public_user(item) for item in users if item.api_key_id == api_key.id or item.api_key_id is None]


@router.post("/tenant/users", response_model=TenantUserResponse, status_code=status.HTTP_201_CREATED)
async def create_tenant_user(
    values: TenantUserCreate,
    authorization: str | None = Header(default=None),
    session: AsyncSession = Depends(get_db),
) -> TenantUserResponse:
    user, api_key = await _authenticate_tenant_user(authorization, session)
    if user.role != "owner":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Tenant owner access is required")
    try:
        member = await TenantUserService(session).add_member(user.tenant_id, api_key.id, values)
    except ValueError as error:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(error)) from error
    await session.commit()
    return _public_user(member)


async def _authenticate_tenant_user(
    authorization: str | None,
    session: AsyncSession,
):
    if authorization is None or not authorization.startswith("Basic "):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Tenant credentials are required")
    try:
        username, password = base64.b64decode(authorization.removeprefix("Basic ")).decode("utf-8").split(":", 1)
    except (ValueError, UnicodeDecodeError):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid tenant credentials")
    authenticated = await TenantUserService(session).authenticate(username, password)
    if authenticated is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid tenant credentials")
    return authenticated


@router.get("/tenant/policy", response_model=PolicyResponse)
async def get_authenticated_key_policy(
    context: TenantContext = Depends(authenticate_api_key),
    session: AsyncSession = Depends(get_db),
) -> PolicyResponse:
    service = PolicyService(session)
    policy = await service.get(context.tenant.id, context.api_key.id)
    if policy is None:
        policy = await service.get(context.tenant.id)
    if policy is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No active policy is configured for this API key")
    return _public_policy(policy)


@router.get("/tenant/context", response_model=dict[str, str])
async def get_tenant_context(
    context: TenantContext = Depends(authenticate_api_key),
) -> dict[str, str]:
    return {
        "tenant_id": str(context.tenant.id),
        "tenant_name": context.tenant.name,
        "api_key_id": context.api_key.key_id,
    }


@router.post("/safety/analyze", response_model=SafetyResponse)
async def analyze_safety(
    values: SafetyRequest,
    request: Request,
    context: TenantContext = Depends(authenticate_api_key),
    session: AsyncSession = Depends(get_db),
) -> SafetyResponse:
    from app.services import PolicyService, RequestService

    policy_service = PolicyService(session)
    policy = await policy_service.get(context.tenant.id, context.api_key.id)
    if policy is None:
        policy = await policy_service.get(context.tenant.id)
    if policy is None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Tenant has no active safety policy")

    policy_config = {
        "BLOCK": set(policy.block_categories),
        "REVIEW": set(policy.review_categories),
        "REDACT": set(policy.redact_categories),
        "ALLOW": set(policy.allowed_categories),
    }
    correlation_id = request.headers.get("X-Correlation-ID", "") or str(__import__("uuid").uuid4())
    worker: SafetyInferenceWorker = request.app.state.inference_worker
    start = datetime.now(UTC)

    try:
        result = worker.analyze(values.prompt, policy_config)
        decision = result["decision"]
        status_value = "OK"
        error_code = None
    except Exception:
        LOGGER.exception("Safety inference failed")
        decision = "BLOCK"
        status_value = "ERROR"
        error_code = "INFERENCE_FAILED"
        result = {
            "decision": decision,
            "risk_score": 1.0,
            "sanitized_prompt": values.prompt,
            "audit_id": str(__import__("uuid").uuid4()),
            "processing_time_ms": round((datetime.now(UTC) - start).total_seconds() * 1000, 2),
            "policy_version": policy.version,
        }

    latency_ms = round((datetime.now(UTC) - start).total_seconds() * 1000, 2)
    request_service = RequestService(session)
    await request_service.record(
        context.tenant.id,
        context.api_key.id,
        values,
        correlation_id=correlation_id,
        decision=decision,
        risk_score=result["risk_score"],
        policy_version=policy.version,
        latency_ms=latency_ms,
        status=status_value,
        error_code=error_code,
    )
    await session.commit()

    return SafetyResponse(
        decision=decision,
        risk_score=float(result["risk_score"]),
        sanitized_prompt=result["sanitized_prompt"],
        audit_id=result["audit_id"],
        processing_time_ms=latency_ms,
        policy_version=policy.version,
        categories=result.get("categories", []),
        pii_entities=result.get("pii_entities", []),
        toxicity=result.get("toxicity", {}),
    )


@router.get("/monitoring/summary", response_model=MonitoringSummary)
async def monitoring_summary(
    context: TenantContext = Depends(authenticate_api_key),
    session: AsyncSession = Depends(get_db),
) -> MonitoringSummary:
    summary = await RequestService(session).summary(context.tenant.id)
    return MonitoringSummary(
        total_requests=int(summary["total_requests"]),
        allowed=int(summary["allowed"]),
        review=int(summary["review"]),
        redact=int(summary["redact"]),
        blocked=int(summary["blocked"]),
        error_rate=float(summary["error_rate"]),
        average_latency_ms=float(summary["average_latency_ms"]),
        average_risk_score=float(summary["average_risk_score"]),
        last_24_hours=int(summary["last_24_hours"]),
    )


@router.get("/monitoring/requests", response_model=list[RequestRecord])
async def list_requests(
    context: TenantContext = Depends(authenticate_api_key),
    session: AsyncSession = Depends(get_db),
    limit: int = 50,
    offset: int = 0,
) -> list[RequestRecord]:
    records = await RequestService(session).list(context.tenant.id, limit, offset)
    return [
        RequestRecord(
            id=record.id,
            correlation_id=record.correlation_id,
            prompt_length=record.prompt_length,
            decision=record.decision,
            risk_score=record.risk_score,
            policy_version=record.policy_version,
            latency_ms=record.latency_ms,
            status=record.status,
            created_at=record.created_at,
            error_code=record.error_code,
        )
        for record in records
    ]
