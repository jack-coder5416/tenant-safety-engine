import { Tag } from 'antd'
import type { SafetyDecision } from '../../types/api'

type StatusBadgeProps = {
  status: SafetyDecision | string
}

const statusColors: Record<string, string> = {
  ALLOW: 'green',
  REVIEW: 'orange',
  REDACT: 'blue',
  BLOCK: 'red',
  OK: 'green',
  ERROR: 'red',
}

export const StatusBadge = ({ status }: StatusBadgeProps) => (
  <Tag color={statusColors[status] ?? 'default'} className="rounded-full px-2.5 py-0.5 text-xs font-semibold">
    {status}
  </Tag>
)
