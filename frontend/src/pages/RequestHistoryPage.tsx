import { Alert, Table, Typography } from 'antd'
import { FileSearchOutlined } from '@ant-design/icons'

import { PageHeader } from '../components/ui/PageHeader'
import { StatusBadge } from '../components/ui/StatusBadge'
import { useRequestHistory } from '../core/hooks/useApi'

const columns = [
  { title: 'Correlation ID', dataIndex: 'correlation_id', key: 'correlation_id', width: 180, render: (value: string) => <Typography.Text copyable className="font-mono text-xs">{value}</Typography.Text> },
  { title: 'Decision', dataIndex: 'decision', key: 'decision', render: (value: string) => <StatusBadge status={value} /> },
  { title: 'Risk', dataIndex: 'risk_score', key: 'risk_score', render: (value: number) => <span className="font-semibold text-slate-700">{value.toFixed(2)}</span> },
  { title: 'Policy', dataIndex: 'policy_version', key: 'policy_version' },
  { title: 'Latency', dataIndex: 'latency_ms', key: 'latency_ms', render: (value: number) => `${value.toFixed(1)} ms` },
  { title: 'Status', dataIndex: 'status', key: 'status' },
  { title: 'Created', dataIndex: 'created_at', key: 'created_at', render: (value: string) => new Date(value).toLocaleString() },
]

export const RequestHistoryPage = () => {
  const { data, isLoading, error } = useRequestHistory(100)
  if (error) return <Alert type="error" message="Unable to load request history" description={error instanceof Error ? error.message : undefined} />
  return <div className="space-y-7"><PageHeader eyebrow="Audit trail" title="Request history" description="Review every analyzed request, decision, policy version, and latency measurement." /><div className="surface-card overflow-hidden"><div className="flex items-center justify-between border-b border-slate-100 px-5 py-4"><div className="flex items-center gap-2 text-sm font-semibold text-slate-700"><FileSearchOutlined className="text-brand-500" /> {data?.length ?? 0} records</div></div><Table columns={columns} dataSource={data ?? []} loading={isLoading} pagination={{ pageSize: 10 }} rowKey="id" /></div></div>
}
