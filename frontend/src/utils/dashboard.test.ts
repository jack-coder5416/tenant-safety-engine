import { describe, expect, it } from 'vitest'

import { buildDashboardStats } from './dashboard'

describe('buildDashboardStats', () => {
  it('returns zeroed statistics when monitoring data is unavailable', () => {
    expect(buildDashboardStats()).toEqual({
      totalRequests: 0,
      allowed: 0,
      review: 0,
      redact: 0,
      blocked: 0,
      averageLatencyMs: 0,
      averageRiskScore: 0,
      errorRate: 0,
    })
  })

  it('maps monitoring API fields to dashboard statistics', () => {
    const stats = buildDashboardStats({
      total_requests: 42,
      allowed: 20,
      review: 8,
      redact: 5,
      blocked: 9,
      error_rate: 0.04,
      average_latency_ms: 123.5,
      average_risk_score: 0.28,
      last_24_hours: 10,
    })

    expect(stats).toEqual({
      totalRequests: 42,
      allowed: 20,
      review: 8,
      redact: 5,
      blocked: 9,
      averageLatencyMs: 123.5,
      averageRiskScore: 0.28,
      errorRate: 0.04,
    })
  })
})
