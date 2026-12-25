import { useMemo } from 'react'
import { Alert, Avatar, Card, Col, List, Progress, Row, Statistic, Typography } from 'antd'
import { ArrowUpRight, CheckCircle2, Clock3, AlertTriangle, ShieldCheck } from 'lucide-react'

import { PageHeader } from '../components/ui/PageHeader'
import { StatusBadge } from '../components/ui/StatusBadge'
import { useMonitoringSummary, useRequestHistory } from '../core/hooks/useApi'
import { buildDashboardStats } from '../utils/dashboard'

export const TenantDashboardPage = () => {
  const { data: summary, isLoading, error } = useMonitoringSummary()
  const { data: history } = useRequestHistory(6)
  const stats = useMemo(() => buildDashboardStats(summary), [summary])

  if (error) return <Alert type="error" message="Unable to load monitoring data" description={error instanceof Error ? error.message : undefined} />

  return (
    <div className="space-y-7">
      <PageHeader eyebrow="Safety operations" title="Good morning, your workspace is protected." description="Monitor request outcomes, policy health, and safety performance from one place." />
      <Row gutter={[16, 16]}>
        <Col xs={24} sm={12} xl={6}>
          <Card className="surface-card h-full p-5" loading={isLoading}>
            <Statistic title="Total requests" value={stats.totalRequests} formatter={(value) => Number(value).toLocaleString()} prefix={<ShieldCheck className="text-brand-500" />} />
          </Card>
        </Col>
        <Col xs={24} sm={12} xl={6}>
          <Card className="surface-card h-full p-5" loading={isLoading}>
            <Statistic title="Allowed safely" value={stats.allowed} formatter={(value) => Number(value).toLocaleString()} prefix={<CheckCircle2 className="text-emerald-500" />} />
          </Card>
        </Col>
        <Col xs={24} sm={12} xl={6}>
          <Card className="surface-card h-full p-5" loading={isLoading}>
            <Statistic title="Average latency" value={stats.averageLatencyMs} formatter={(value) => `${Number(value).toFixed(1)} ms`} prefix={<Clock3 className="text-amber-500" />} />
          </Card>
        </Col>
        <Col xs={24} sm={12} xl={6}>
          <Card className="surface-card h-full p-5" loading={isLoading}>
            <Statistic title="Risk score" value={stats.averageRiskScore} formatter={(value) => Number(value).toFixed(2)} prefix={<AlertTriangle className="text-rose-500" />} />
          </Card>
        </Col>
      </Row>

      <Row gutter={[16, 16]}>
        <Col xs={24} xl={16}>
          <Card className="surface-card p-5 sm:p-6">
            <div className="mb-6 flex items-center justify-between">
              <div><Typography.Title level={3} className="m-0 text-base">Recent activity</Typography.Title><Typography.Text className="text-sm text-slate-500">Latest safety decisions</Typography.Text></div>
              <div className="rounded-full bg-emerald-50 px-3 py-1 text-xs font-semibold text-emerald-600">Live</div>
            </div>
            <List
              loading={isLoading}
              dataSource={history ?? []}
              locale={{ emptyText: 'No requests have been analyzed yet.' }}
              renderItem={(item) => (
                <List.Item className="border-b border-slate-100 px-0 last:border-0" actions={[<StatusBadge status={item.decision} key="decision" />]}>
                  <List.Item.Meta
                    avatar={<Avatar className="bg-slate-100 text-slate-600" icon={<ShieldCheck />} />}
                    title={<span className="line-clamp-1 text-sm font-semibold text-slate-700">{item.correlation_id}</span>}
                    description={<span className="text-xs text-slate-400">{new Date(item.created_at).toLocaleString()}</span>}
                  />
                  <div className="hidden items-center gap-2 text-xs text-slate-400 sm:flex"><Clock3 /> {item.latency_ms} ms</div>
                </List.Item>
              )}
            />
          </Card>
        </Col>
        <Col xs={24} xl={8}>
          <Card className="surface-card overflow-hidden p-5 sm:p-6">
            <Typography.Title level={3} className="m-0 text-base">Decision distribution</Typography.Title>
            <div className="mt-7 space-y-5">
              {[
                { label: 'Allowed', value: stats.allowed, total: stats.totalRequests, color: 'bg-emerald-500' },
                { label: 'Review', value: stats.review, total: stats.totalRequests, color: 'bg-amber-500' },
                { label: 'Redacted', value: stats.redact, total: stats.totalRequests, color: 'bg-blue-500' },
                { label: 'Blocked', value: stats.blocked, total: stats.totalRequests, color: 'bg-rose-500' },
              ].map((item) => (
                <div key={item.label}>
                  <div className="mb-2 flex justify-between text-xs"><span className="font-semibold text-slate-600">{item.label}</span><span className="text-slate-400">{item.value}</span></div>
                  <Progress percent={item.total ? (item.value / item.total) * 100 : 0} strokeColor={item.color} showInfo={false} />
                </div>
              ))}
            </div>
            <div className="mt-8 rounded-xl bg-brand-50 p-4"><div className="flex items-center gap-2 text-sm font-semibold text-brand-700"><ArrowUpRight /> Policy health</div><p className="mt-1 text-xs leading-5 text-brand-600">Active policy is applied to every analysis request.</p></div>
          </Card>
        </Col>
      </Row>
    </div>
  )
}
