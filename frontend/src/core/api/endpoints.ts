import { apiClient } from './client'
import type {
  ApiKeyCreatedResponse,
  ApiKeyResponse,
  MonitoringSummary,
  PolicyResponse,
  PolicyUpdate,
  RequestRecord,
  SafetyRequest,
  SafetyResponse,
  Tenant,
  TenantCreate,
  TenantUpdate,
  TenantUser,
  TenantUserCreate,
  BenchmarkReport,
  BenchmarkCase,
  BenchmarkCaseCreate,
  BenchmarkCaseUpdate,
} from '../../types/api'

export const getMonitoringSummary = async (): Promise<MonitoringSummary> => {
  const { data } = await apiClient.get<MonitoringSummary>('/api/v1/monitoring/summary')
  return data
}

export const analyzePrompt = async (prompt: string): Promise<SafetyResponse> => {
  const payload: SafetyRequest = { prompt }
  const { data } = await apiClient.post<SafetyResponse>('/api/v1/safety/analyze', payload)
  return data
}

export const getRequestHistory = async (limit = 50, offset = 0): Promise<RequestRecord[]> => {
  const { data } = await apiClient.get<RequestRecord[]>('/api/v1/monitoring/requests', { params: { limit, offset } })
  return data
}

export const getTenants = async (): Promise<Tenant[]> => {
  const { data } = await apiClient.get<Tenant[]>('/api/v1/admin/tenants')
  return data
}

export const createTenant = async (values: TenantCreate): Promise<Tenant> => {
  const { data } = await apiClient.post<Tenant>('/api/v1/admin/tenants', values)
  return data
}

export const updateTenant = async (id: string, values: TenantUpdate): Promise<Tenant> => {
  const { data } = await apiClient.patch<Tenant>(`/api/v1/admin/tenants/${id}`, values)
  return data
}

export const deactivateTenant = async (id: string): Promise<void> => {
  await apiClient.delete(`/api/v1/admin/tenants/${id}`)
}

export const getApiKeys = async (tenantId: string): Promise<ApiKeyResponse[]> => {
  const { data } = await apiClient.get<ApiKeyResponse[]>(`/api/v1/admin/tenants/${tenantId}/keys`)
  return data
}

export const createApiKey = async (
  tenantId: string,
  name: string,
  ttlDays = 365,
  ownerUsername?: string,
  ownerPassword?: string,
): Promise<ApiKeyCreatedResponse> => {
  const { data } = await apiClient.post<ApiKeyCreatedResponse>(
    `/api/v1/admin/tenants/${tenantId}/keys`,
    {
      name,
      ttl_days: ttlDays,
      owner_username: ownerUsername || null,
      owner_password: ownerPassword || null,
    },
  )
  return data
}

export const rotateApiKey = async (tenantId: string, keyId: string): Promise<{ key: string; key_id: string; expires_at: string }> => {
  const { data } = await apiClient.post(`/api/v1/admin/tenants/${tenantId}/keys/${keyId}/rotate`)
  return data
}

export const revokeApiKey = async (tenantId: string, keyId: string): Promise<void> => {
  await apiClient.delete(`/api/v1/admin/tenants/${tenantId}/keys/${keyId}`)
}

export const getPolicy = async (tenantId: string): Promise<PolicyResponse> => {
  const { data } = await apiClient.get<PolicyResponse>(`/api/v1/admin/tenants/${tenantId}/policies`)
  return data
}

export const updatePolicy = async (tenantId: string, values: PolicyUpdate): Promise<PolicyResponse> => {
  const { data } = await apiClient.put<PolicyResponse>(`/api/v1/admin/tenants/${tenantId}/policies`, values)
  return data
}

export const getAuthenticatedKeyPolicy = async (): Promise<PolicyResponse> => {
  const { data } = await apiClient.get<PolicyResponse>('/api/v1/tenant/policy')
  return data
}

export const getApiKeyPolicy = async (tenantId: string, keyId: string): Promise<PolicyResponse> => {
  const { data } = await apiClient.get<PolicyResponse>(`/api/v1/admin/tenants/${tenantId}/keys/${keyId}/policy`)
  return data
}

export const updateApiKeyPolicy = async (tenantId: string, keyId: string, values: PolicyUpdate): Promise<PolicyResponse> => {
  const { data } = await apiClient.put<PolicyResponse>(`/api/v1/admin/tenants/${tenantId}/keys/${keyId}/policy`, values)
  return data
}

export const getAdminTenantUsers = async (tenantId: string): Promise<TenantUser[]> => {
  const { data } = await apiClient.get<TenantUser[]>(`/api/v1/admin/tenants/${tenantId}/users`)
  return data
}

export const createAdminTenantUser = async (tenantId: string, values: TenantUserCreate): Promise<TenantUser> => {
  const { data } = await apiClient.post<TenantUser>(`/api/v1/admin/tenants/${tenantId}/users`, values)
  return data
}

export const getTenantUsers = async (): Promise<TenantUser[]> => {
  const { data } = await apiClient.get<TenantUser[]>('/api/v1/tenant/users')
  return data
}

export const createTenantUser = async (values: TenantUserCreate): Promise<TenantUser> => {
  const { data } = await apiClient.post<TenantUser>('/api/v1/tenant/users', values)
  return data
}

export const runRedTeamBenchmark = async (): Promise<BenchmarkReport> => {
  const { data } = await apiClient.post<BenchmarkReport>('/api/v1/admin/benchmark/red-team')
  return data
}

export const getBenchmarkCases = async (): Promise<BenchmarkCase[]> => {
  const { data } = await apiClient.get<BenchmarkCase[]>('/api/v1/admin/benchmark/cases')
  return data
}

export const createBenchmarkCase = async (values: BenchmarkCaseCreate): Promise<BenchmarkCase> => {
  const { data } = await apiClient.post<BenchmarkCase>('/api/v1/admin/benchmark/cases', values)
  return data
}

export const updateBenchmarkCase = async (id: string, values: BenchmarkCaseUpdate): Promise<BenchmarkCase> => {
  const { data } = await apiClient.patch<BenchmarkCase>(`/api/v1/admin/benchmark/cases/${id}`, values)
  return data
}

export const deleteBenchmarkCase = async (id: string): Promise<void> => {
  await apiClient.delete(`/api/v1/admin/benchmark/cases/${id}`)
}
