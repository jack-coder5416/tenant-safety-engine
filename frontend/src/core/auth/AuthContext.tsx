import { useCallback, useMemo, useState, type ReactNode } from 'react'

import { apiClient } from '../api/client'
import type { AuthSession, UserRole } from '../../types/api'
import { AuthContext, type AuthContextValue } from './auth-context'

export const AuthProvider = ({ children }: { children: ReactNode }) => {
  const [session, setSession] = useState<AuthSession | null>(null)

  const login = useCallback(async (credentialOrUsername: string, passwordOrRole?: string | UserRole, role: UserRole = 'tenant') => {
    if (role === 'tenant') {
      if (typeof passwordOrRole === 'string' && passwordOrRole !== 'tenant') {
        delete apiClient.defaults.headers.common['X-API-Key']
        const basicCredentials = btoa(`${credentialOrUsername}:${passwordOrRole}`)
        const { data } = await apiClient.post<{
          tenant_id: string
          tenant_name: string
          api_key_id: string
          username: string
          role: string
        }>('/api/v1/tenant/login', { username: credentialOrUsername, password: passwordOrRole })
        apiClient.defaults.headers.common.Authorization = `Basic ${basicCredentials}`
        setSession({
          role: 'tenant',
          tenant_id: data.tenant_id,
          tenant_name: data.tenant_name,
          api_key_id: data.api_key_id,
          username: data.username,
        })
        return
      }
      if (typeof passwordOrRole !== 'string' || passwordOrRole !== 'tenant') {
        throw new Error('Enter tenant credentials')
      }
      delete apiClient.defaults.headers.common.Authorization
      await apiClient.get('/api/v1/monitoring/summary', { headers: { 'X-API-Key': credentialOrUsername } })
      const { data: tenantContext } = await apiClient.get<{ tenant_id: string; tenant_name: string; api_key_id: string }>(
        '/api/v1/tenant/context',
        { headers: { 'X-API-Key': credentialOrUsername } },
      )
      apiClient.defaults.headers.common['X-API-Key'] = credentialOrUsername
      setSession({ role: 'tenant', ...tenantContext })
      return
    }

    if (typeof passwordOrRole !== 'string') {
      throw new Error('Enter both username and password')
    }
    if (!credentialOrUsername || !passwordOrRole) throw new Error('Enter both username and password')

    delete apiClient.defaults.headers.common['X-API-Key']
    const basicCredentials = btoa(`${credentialOrUsername}:${passwordOrRole}`)
    await apiClient.get('/api/v1/admin/tenants', {
      headers: { Authorization: `Basic ${basicCredentials}` },
    })
    apiClient.defaults.headers.common.Authorization = `Basic ${basicCredentials}`
    setSession({ role: 'admin', username: credentialOrUsername })
  }, [])

  const logout = useCallback(async () => {
    delete apiClient.defaults.headers.common['X-API-Key']
    delete apiClient.defaults.headers.common.Authorization
    setSession(null)
  }, [])

  const value = useMemo<AuthContextValue>(() => ({
    session,
    isLoading: false,
    isAuthenticated: Boolean(session),
    login,
    logout,
  }), [login, logout, session])

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}
