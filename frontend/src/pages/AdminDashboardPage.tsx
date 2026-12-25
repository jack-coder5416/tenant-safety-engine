import { Alert, Card, Col, List, Row, Statistic, Typography } from 'antd'
import { ShieldCheck, Users, UserPlus } from 'lucide-react'

import { PageHeader } from '../components/ui/PageHeader'
import { useTenants } from '../core/hooks/useApi'

export const AdminDashboardPage = () => {
  const { data: tenants, isLoading, error } = useTenants()
  if (error) return <Alert type="error" message="Unable to load tenant administration data" description={error instanceof Error ? error.message : undefined} />
  return <div className="space-y-7"><PageHeader eyebrow="Platform administration" title="Safety platform overview" description="Monitor tenant adoption, active integrations, and platform health." /><Row gutter={[16, 16]}><Col xs={24} sm={12} lg={8}><Card className="surface-card h-full p-5"><Statistic title="Active tenants" value={tenants?.filter((tenant) => tenant.is_active).length ?? 0} prefix={<Users className="text-brand-500" />} /></Card></Col><Col xs={24} sm={12} lg={8}><Card className="surface-card h-full p-5"><Statistic title="Total tenant records" value={tenants?.length ?? 0} prefix={<ShieldCheck className="text-emerald-500" />} /></Card></Col></Row><Card className="surface-card p-5 sm:p-6"><Typography.Title level={3} className="m-0 text-base">Tenant registry</Typography.Title><List loading={isLoading} dataSource={tenants ?? []} locale={{ emptyText: 'No tenants have been created.' }} renderItem={(tenant) => <List.Item actions={[<span key="status" className={`rounded-full px-2.5 py-1 text-xs font-semibold ${tenant.is_active ? 'bg-emerald-50 text-emerald-600' : 'bg-slate-100 text-slate-500'}`}>{tenant.is_active ? 'Active' : 'Inactive'}</span>]}><List.Item.Meta avatar={<div className="flex h-10 w-10 items-center justify-center rounded-xl bg-brand-50 text-brand-600"><UserPlus /></div>} title={tenant.name} description={`/${tenant.slug} · ${new Date(tenant.created_at).toLocaleDateString()}`} /></List.Item>} /></Card></div>
}
