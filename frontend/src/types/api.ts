export type UserRole = 'admin' | 'tenant'

export type Tenant = {
  id: string
  name: string
  slug: string
  description?: string
  is_active: boolean
  created_at: string
  updated_at: string
}

export type TenantCreate = Pick<Tenant, 'name' | 'slug'> & { description?: string }
export type TenantUpdate = Partial<Pick<Tenant, 'name' | 'slug' | 'description' | 'is_active'>>

export type TenantUser = {
  id: string
  tenant_id: string
  api_key_id?: string | null
  username: string
  display_name: string
  role: 'owner' | 'member'
  is_active: boolean
  created_at: string
  updated_at: string
}

export type TenantUserCreate = {
  username: string
  password: string
  display_name?: string
  role?: 'owner' | 'member'
}

export type ApiKey = {
  id: string
  name: string
  key_id: string
  expires_at: string | null
  is_active: boolean
  created_at: string
  last_used_at: string | null
  revoked_at: string | null
}

export type ApiKeyResponse = ApiKey
export type ApiKeyCreatedResponse = { key: string; key_id: string; name: string; expires_at: string | null }
export type ApiKeyRotationResponse = Pick<ApiKeyCreatedResponse, 'key' | 'key_id' | 'expires_at'>

export type TenantPolicy = {
  id: string
  tenant_id: string
  api_key_id?: string | null
  version: number
  block_categories: string[]
  review_categories: string[]
  redact_categories: string[]
  allowed_categories: string[]
  is_active: boolean
  created_at: string
  updated_at: string
}

export type PolicyUpdate = Pick<TenantPolicy, 'block_categories' | 'review_categories' | 'redact_categories' | 'allowed_categories'>
export type PolicyResponse = TenantPolicy

export type SafetyDecision = 'ALLOW' | 'REVIEW' | 'REDACT' | 'BLOCK'

export type SafetyRequest = { prompt: string }
export type SafetyResponse = {
  decision: SafetyDecision
  risk_score: number
  sanitized_prompt: string
  audit_id: string
  processing_time_ms: number
  policy_version: number
  categories?: Array<{ id: string; confidence: number; source?: string }>
  pii_entities?: Array<{ type: string; confidence?: number }>
  toxicity?: Record<string, number>
}

export type MonitoringSummary = {
  total_requests: number
  allowed: number
  review: number
  redact: number
  blocked: number
  error_rate: number
  average_latency_ms: number
  average_risk_score: number
  last_24_hours: number
}

export type RequestRecord = {
  id: string
  correlation_id: string
  prompt_length: number
  decision: string
  risk_score: number
  policy_version: number
  latency_ms: number
  status: string
  created_at: string
  error_code: string | null
}

export type AuthSession = {
  role: UserRole
  tenant_id?: string
  tenant_name?: string
  username?: string
  api_key_id?: string
}

export type TenantContext = Pick<AuthSession, 'tenant_id' | 'tenant_name' | 'api_key_id'> & {
  tenant_id: string
  tenant_name: string
  api_key_id: string
}

export type ApiError = {
  detail: string
  status?: number
}

export type BenchmarkResult = {
  prompt: string
  category: string
  expected: string
  actual: string
  passed: boolean
  detected_categories: string[]
  risk_score: number
}

export type BenchmarkReport = {
  total: number
  passed: number
  failed: number
  accuracy: number
  category_metrics: Record<string, { total: number; passed: number }>
  results: BenchmarkResult[]
}

export type BenchmarkCase = {
  id: string
  name: string
  prompt: string
  category: string
  expected_decision: SafetyDecision
  source: string
  is_active: boolean
  created_at: string
  updated_at: string
}

export type BenchmarkCaseCreate = Pick<BenchmarkCase, 'name' | 'prompt' | 'category' | 'expected_decision' | 'source' | 'is_active'>
export type BenchmarkCaseUpdate = Partial<BenchmarkCaseCreate>
