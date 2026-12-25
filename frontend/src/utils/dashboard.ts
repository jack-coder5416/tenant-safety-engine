import type { MonitoringSummary } from '../types/api'

export type DashboardStats = {
  totalRequests: number
  allowed: number
  review: number
  redact: number
  blocked: number
  averageLatencyMs: number
  averageRiskScore: number
  errorRate: number
}

export const buildDashboardStats = (summary?: MonitoringSummary): DashboardStats => ({
  totalRequests: summary?.total_requests ?? 0,
  allowed: summary?.allowed ?? 0,
  review: summary?.review ?? 0,
  redact: summary?.redact ?? 0,
  blocked: summary?.blocked ?? 0,
  averageLatencyMs: summary?.average_latency_ms ?? 0,
  averageRiskScore: summary?.average_risk_score ?? 0,
  errorRate: summary?.error_rate ?? 0,
})
