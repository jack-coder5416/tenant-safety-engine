import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import {
  analyzePrompt,
  createApiKey,
  createTenant,
  deactivateTenant,
  getApiKeys,
  getApiKeyPolicy,
  getAuthenticatedKeyPolicy,
  getMonitoringSummary,
  getPolicy,
  getRequestHistory,
  getTenants,
  revokeApiKey,
  rotateApiKey,
  updatePolicy,
  updateApiKeyPolicy,
  updateTenant,
  runRedTeamBenchmark,
  getBenchmarkCases,
  createBenchmarkCase,
  updateBenchmarkCase,
  deleteBenchmarkCase,
} from '../api/endpoints'
import type { BenchmarkCaseUpdate, PolicyUpdate, TenantUpdate } from '../../types/api'

const queryKeys = {
  monitoring: ['monitoring'] as const,
  history: ['history'] as const,
  tenants: ['tenants'] as const,
  tenant: (id: string) => ['tenant', id] as const,
  keys: (id: string) => ['keys', id] as const,
  policy: (id: string) => ['policy', id] as const,
}

export const useMonitoringSummary = () => useQuery({ queryKey: queryKeys.monitoring, queryFn: getMonitoringSummary })
export const useRequestHistory = (limit = 50, offset = 0) => useQuery({
  queryKey: [...queryKeys.history, limit, offset],
  queryFn: () => getRequestHistory(limit, offset),
})

export const useAnalyzePrompt = () => useMutation({ mutationFn: analyzePrompt })

export const useTenants = () => useQuery({ queryKey: queryKeys.tenants, queryFn: getTenants })
export const useCreateTenant = () => {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: createTenant,
    onSuccess: () => void queryClient.invalidateQueries({ queryKey: queryKeys.tenants }),
  })
}
export const useUpdateTenant = () => {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ id, values }: { id: string; values: TenantUpdate }) => updateTenant(id, values),
    onSuccess: () => void queryClient.invalidateQueries({ queryKey: queryKeys.tenants }),
  })
}
export const useDeactivateTenant = () => {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (id: string) => deactivateTenant(id),
    onSuccess: () => void queryClient.invalidateQueries({ queryKey: queryKeys.tenants }),
  })
}

export const useApiKeys = (tenantId: string) => useQuery({ queryKey: queryKeys.keys(tenantId), queryFn: () => getApiKeys(tenantId), enabled: Boolean(tenantId) })
export const useCreateApiKey = (tenantId: string) => {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (values: { name: string; ownerUsername?: string; ownerPassword?: string }) =>
      createApiKey(tenantId, values.name, 365, values.ownerUsername, values.ownerPassword),
    onSuccess: () => void queryClient.invalidateQueries({ queryKey: queryKeys.keys(tenantId) }),
  })
}
export const useRotateApiKey = (tenantId: string) => {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (keyId: string) => rotateApiKey(tenantId, keyId),
    onSuccess: () => void queryClient.invalidateQueries({ queryKey: queryKeys.keys(tenantId) }),
  })
}
export const useRevokeApiKey = (tenantId: string) => {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (keyId: string) => revokeApiKey(tenantId, keyId),
    onSuccess: () => void queryClient.invalidateQueries({ queryKey: queryKeys.keys(tenantId) }),
  })
}

export const usePolicy = (tenantId: string) => useQuery({ queryKey: queryKeys.policy(tenantId), queryFn: () => getPolicy(tenantId), enabled: Boolean(tenantId) })
export const useAuthenticatedKeyPolicy = () => useQuery({ queryKey: ['authenticated-key-policy'], queryFn: getAuthenticatedKeyPolicy })
export const useApiKeyPolicy = (tenantId: string, keyId: string | null) => useQuery({
  queryKey: [...queryKeys.policy(tenantId), keyId],
  queryFn: () => getApiKeyPolicy(tenantId, keyId!),
  enabled: Boolean(tenantId && keyId),
})
export const useUpdateApiKeyPolicy = (tenantId: string, keyId: string) => {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (values: PolicyUpdate) => updateApiKeyPolicy(tenantId, keyId, values),
    onSuccess: () => void queryClient.invalidateQueries({ queryKey: [...queryKeys.policy(tenantId), keyId] }),
  })
}
export const useUpdatePolicy = (tenantId: string) => {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (values: PolicyUpdate) => updatePolicy(tenantId, values),
    onSuccess: () => void queryClient.invalidateQueries({ queryKey: queryKeys.policy(tenantId) }),
  })
}

export const useRedTeamBenchmark = () => useMutation({
  mutationFn: runRedTeamBenchmark,
})

export const useBenchmarkCases = () => useQuery({
  queryKey: ['benchmark-cases'],
  queryFn: getBenchmarkCases,
})

export const useCreateBenchmarkCase = () => {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: createBenchmarkCase,
    onSuccess: () => void queryClient.invalidateQueries({ queryKey: ['benchmark-cases'] }),
  })
}

export const useUpdateBenchmarkCase = () => {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ id, values }: { id: string; values: BenchmarkCaseUpdate }) => updateBenchmarkCase(id, values),
    onSuccess: () => void queryClient.invalidateQueries({ queryKey: ['benchmark-cases'] }),
  })
}

export const useDeleteBenchmarkCase = () => {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: deleteBenchmarkCase,
    onSuccess: () => void queryClient.invalidateQueries({ queryKey: ['benchmark-cases'] }),
  })
}
