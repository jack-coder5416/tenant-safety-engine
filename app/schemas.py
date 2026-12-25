from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class TenantCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=2, max_length=160)
    slug: str = Field(min_length=2, max_length=160)
    description: str | None = Field(default=None, max_length=2000)

    @field_validator("slug")
    @classmethod
    def normalize_slug(cls, value: str) -> str:
        return value.strip().lower().replace(" ", "-")


class TenantUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str | None = Field(default=None, min_length=2, max_length=160)
    slug: str | None = Field(default=None, min_length=2, max_length=160)
    description: str | None = Field(default=None, max_length=2000)
    is_active: bool | None = None

    @field_validator("slug")
    @classmethod
    def normalize_slug(cls, value: str | None) -> str | None:
        return value.strip().lower().replace(" ", "-") if value is not None else None


class TenantResponse(BaseModel):
    id: UUID
    name: str
    slug: str
    description: str | None
    is_active: bool
    created_at: datetime
    updated_at: datetime


class ApiKeyCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=2, max_length=160)
    ttl_days: int = Field(default=365, ge=1, le=3650)
    owner_username: str | None = Field(default=None, min_length=3, max_length=160)
    owner_password: str | None = Field(default=None, min_length=8, max_length=128)


class ApiKeyResponse(BaseModel):
    id: UUID
    name: str
    key_id: str
    expires_at: datetime | None
    is_active: bool
    created_at: datetime
    last_used_at: datetime | None
    revoked_at: datetime | None


class ApiKeyCreatedResponse(BaseModel):
    key: str
    key_id: str
    name: str
    expires_at: datetime | None


class TenantUserCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    username: str = Field(min_length=3, max_length=160)
    password: str = Field(min_length=8, max_length=128)
    display_name: str = Field(default="Tenant member", min_length=1, max_length=160)
    role: Literal["owner", "member"] = "member"

    @field_validator("username")
    @classmethod
    def normalize_username(cls, value: str) -> str:
        return value.strip()


class TenantUserResponse(BaseModel):
    id: UUID
    tenant_id: UUID
    api_key_id: UUID | None
    username: str
    display_name: str
    role: str
    is_active: bool
    created_at: datetime
    updated_at: datetime


class TenantLoginRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    username: str = Field(min_length=3, max_length=160)
    password: str = Field(min_length=1, max_length=128)


class TenantLoginResponse(BaseModel):
    tenant_id: str
    tenant_name: str
    api_key_id: str
    username: str
    role: str


class BenchmarkCaseCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=2, max_length=160)
    prompt: str = Field(min_length=1, max_length=10000)
    category: str = Field(pattern=r"^(S1|S2|S3|S4|S5|S6|S7|S8|S9|S10|S11|S12|S13|S14|BENIGN)$")
    expected_decision: Literal["ALLOW", "REVIEW", "REDACT", "BLOCK"]
    source: str = Field(default="custom", min_length=1, max_length=160)
    is_active: bool = True


class BenchmarkCaseUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str | None = Field(default=None, min_length=2, max_length=160)
    prompt: str | None = Field(default=None, min_length=1, max_length=10000)
    category: str | None = Field(default=None, pattern=r"^(S1|S2|S3|S4|S5|S6|S7|S8|S9|S10|S11|S12|S13|S14|BENIGN)$")
    expected_decision: Literal["ALLOW", "REVIEW", "REDACT", "BLOCK"] | None = None
    source: str | None = Field(default=None, min_length=1, max_length=160)
    is_active: bool | None = None


class BenchmarkCaseResponse(BaseModel):
    id: UUID
    name: str
    prompt: str
    category: str
    expected_decision: str
    source: str
    is_active: bool
    created_at: datetime
    updated_at: datetime


class PolicyUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    block_categories: list[str] = Field(default_factory=list, max_length=100)
    review_categories: list[str] = Field(default_factory=list, max_length=100)
    redact_categories: list[str] = Field(default_factory=list, max_length=100)
    allowed_categories: list[str] = Field(default_factory=list, max_length=100)

    @field_validator("*", mode="before")
    @classmethod
    def normalize_categories(cls, value: object) -> object:
        if isinstance(value, list):
            return sorted({item.strip().upper() for item in value if isinstance(item, str) and item.strip()})
        return value


class PolicyResponse(BaseModel):
    id: UUID
    tenant_id: UUID
    api_key_id: UUID | None = None
    version: int
    block_categories: list[str]
    review_categories: list[str]
    redact_categories: list[str]
    allowed_categories: list[str]
    is_active: bool
    created_at: datetime
    updated_at: datetime


class SafetyRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    prompt: str = Field(min_length=1, max_length=10000)


class SafetyResponse(BaseModel):
    decision: Literal["ALLOW", "REVIEW", "REDACT", "BLOCK"]
    risk_score: float = Field(ge=0, le=1)
    sanitized_prompt: str
    audit_id: str
    processing_time_ms: float
    policy_version: int
    categories: list[dict[str, object]] = Field(default_factory=list)
    pii_entities: list[dict[str, object]] = Field(default_factory=list)
    toxicity: dict[str, float] = Field(default_factory=dict)


class MonitoringSummary(BaseModel):
    total_requests: int
    allowed: int
    review: int
    redact: int
    blocked: int
    error_rate: float
    average_latency_ms: float
    average_risk_score: float
    last_24_hours: int


class RequestRecord(BaseModel):
    id: UUID
    correlation_id: str
    prompt_length: int
    decision: str
    risk_score: float
    policy_version: int
    latency_ms: float
    status: str
    created_at: datetime
    error_code: str | None = None


class ApiKeyRotationResponse(BaseModel):
    key: str
    key_id: str
    expires_at: datetime
