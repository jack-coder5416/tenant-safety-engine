import { describe, expect, it } from 'vitest'

import { hasRole } from './roles'

describe('hasRole', () => {
  it('allows an admin session to access admin routes', () => {
    expect(hasRole('admin', { role: 'admin', username: 'admin' })).toBe(true)
  })

  it('rejects a tenant session for admin-only access', () => {
    expect(hasRole('admin', { role: 'tenant', api_key_id: 'memory-only' })).toBe(false)
  })

  it('handles an unauthenticated session safely', () => {
    expect(hasRole('tenant', null)).toBe(false)
  })
})
