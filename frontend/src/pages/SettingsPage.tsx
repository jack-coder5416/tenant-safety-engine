import { useEffect, useState } from 'react'
import { Alert, Button, Card, Descriptions, Form, Input, Modal, Table, Tag, Typography, message } from 'antd'
import { ShieldCheck } from 'lucide-react'

import { PageHeader } from '../components/ui/PageHeader'
import { useAuth } from '../core/auth/useAuth'
import { useAuthenticatedKeyPolicy } from '../core/hooks/useApi'
import { createTenantUser, getTenantUsers } from '../core/api/endpoints'
import type { TenantUser, TenantUserCreate } from '../types/api'

const categoryFields = [
  { key: 'block_categories', label: 'Block' },
  { key: 'review_categories', label: 'Review' },
  { key: 'redact_categories', label: 'Redact' },
  { key: 'allowed_categories', label: 'Allow' },
] as const

export const SettingsPage = () => {
  const { session } = useAuth()
  const { data: policy, isLoading, error } = useAuthenticatedKeyPolicy()
  const [users, setUsers] = useState<TenantUser[]>([])
  const [usersLoading, setUsersLoading] = useState(false)
  const [memberModalOpen, setMemberModalOpen] = useState(false)
  const [memberForm] = Form.useForm<TenantUserCreate>()
  const [messageApi, messageContext] = message.useMessage()

  useEffect(() => {
    if (session?.role !== 'tenant') return
    setUsersLoading(true)
    getTenantUsers()
      .then(setUsers)
      .catch((userError) => messageApi.error(userError instanceof Error ? userError.message : 'Unable to load tenant users'))
      .finally(() => setUsersLoading(false))
  }, [session, messageApi])

  const submitMember = async (values: TenantUserCreate) => {
    try {
      const created = await createTenantUser({ ...values, role: 'member' })
      setUsers((current) => [created, ...current])
      setMemberModalOpen(false)
      memberForm.resetFields()
      messageApi.success('Tenant member added')
    } catch (memberError) {
      messageApi.error(memberError instanceof Error ? memberError.message : 'Unable to add tenant member')
    }
  }

  return (
    <div className="space-y-7">
      {messageContext}
      <PageHeader eyebrow="Tenant controls" title="API key policy" description="View the active safety policy applied to this authenticated API key." />
      {error ? <Alert type="error" showIcon message="Unable to load policy for this API key" description={error instanceof Error ? error.message : undefined} /> : null}
      <Card className="surface-card p-5 sm:p-7" loading={isLoading}>
        <div className="mb-6 flex items-center gap-3">
          <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-emerald-50 text-emerald-700"><ShieldCheck /></div>
          <div>
            <Typography.Title level={3} className="m-0 text-base">Active safety policy</Typography.Title>
            <Typography.Text className="text-sm text-slate-500">{policy ? `Version ${policy.version} · Active` : 'No policy has been configured for this key.'}</Typography.Text>
          </div>
        </div>
        <Descriptions size="small" column={{ xs: 1, sm: 2 }}>
          <Descriptions.Item label="Workspace">{session?.tenant_name ?? 'Tenant workspace'}</Descriptions.Item>
          <Descriptions.Item label="API key ID">{session?.api_key_id ?? 'Unavailable'}</Descriptions.Item>
        </Descriptions>
        <div className="mt-6 grid gap-5 md:grid-cols-2">
          {categoryFields.map(({ key, label }) => (
            <section key={key} className="border-t border-slate-200 pt-4">
              <Typography.Text className="text-sm font-semibold text-slate-700">{label} categories</Typography.Text>
              <div className="mt-3 flex min-h-8 flex-wrap gap-2">
                {policy?.[key].length ? policy[key].map((category) => <Tag key={category}>{category}</Tag>) : <Typography.Text type="secondary">None configured</Typography.Text>}
              </div>
            </section>
          ))}
        </div>
      </Card>
      <Card className="surface-card overflow-hidden" styles={{ body: { padding: 0 } }}>
        <div className="flex items-center justify-between border-b border-slate-200 px-5 py-4">
          <div>
            <Typography.Title level={3} className="m-0 text-base">Tenant users</Typography.Title>
            <Typography.Text type="secondary">Users sharing this tenant API key group</Typography.Text>
          </div>
          {session?.username ? <Button type="primary" onClick={() => setMemberModalOpen(true)}>Add member</Button> : null}
        </div>
        <Table<TenantUser>
          size="middle"
          loading={usersLoading}
          dataSource={users}
          rowKey="id"
          pagination={{ pageSize: 6, showSizeChanger: false }}
          columns={[
            { title: 'Member', dataIndex: 'display_name', render: (name: string, user) => <><strong>{name}</strong><span className="mt-1 block text-xs text-slate-500">{user.username}</span></> },
            { title: 'Role', dataIndex: 'role', width: 120, render: (role: string) => <Tag color={role === 'owner' ? 'blue' : 'default'}>{role.toUpperCase()}</Tag> },
            { title: 'Status', dataIndex: 'is_active', width: 120, render: (active: boolean) => <Tag color={active ? 'success' : 'default'}>{active ? 'ACTIVE' : 'INACTIVE'}</Tag> },
          ]}
        />
      </Card>
      <Modal title="Add tenant member" open={memberModalOpen} onCancel={() => setMemberModalOpen(false)} footer={null} destroyOnClose>
        <Form form={memberForm} layout="vertical" onFinish={submitMember}>
          <Form.Item label="Display name" name="display_name" rules={[{ required: true, min: 1, max: 160 }]}><Input /></Form.Item>
          <Form.Item label="Username" name="username" rules={[{ required: true, min: 3, max: 160 }]}><Input /></Form.Item>
          <Form.Item label="Password" name="password" rules={[{ required: true, min: 8, max: 128 }]}><Input.Password /></Form.Item>
          <div className="flex justify-end gap-2"><Button onClick={() => setMemberModalOpen(false)}>Cancel</Button><Button type="primary" htmlType="submit">Add member</Button></div>
        </Form>
      </Modal>
      <Alert type="info" showIcon message="Policy changes are managed by your platform administrator" description="Each API key can have its own policy. Contact your administrator to configure or update this key's categories." />
    </div>
  )
}
