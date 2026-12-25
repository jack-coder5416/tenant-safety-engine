import { useEffect, useState } from 'react'
import { Alert, Button, Card, Descriptions, Form, Input, Modal, Select, Space, Table, Tag, Typography, message } from 'antd'
import { CopyOutlined, DeleteOutlined, EditOutlined, KeyOutlined, PlusOutlined, SettingOutlined } from '@ant-design/icons'

import { PageHeader } from '../components/ui/PageHeader'
import type { ApiKeyCreatedResponse, ApiKeyResponse, PolicyUpdate, Tenant, TenantUser, TenantUserCreate } from '../types/api'
import {
  useApiKeyPolicy,
  useApiKeys,
  useCreateApiKey,
  useCreateTenant,
  useRevokeApiKey,
  useRotateApiKey,
  useTenants,
  useUpdateApiKeyPolicy,
  useUpdateTenant,
} from '../core/hooks/useApi'
import { createAdminTenantUser, getAdminTenantUsers } from '../core/api/endpoints'

const categoryOptions = Array.from({ length: 14 }, (_, index) => ({
  label: `S${index + 1}`,
  value: `S${index + 1}`,
}))

const maskValue = (value: string) => value.length < 10 ? '••••••' : `${value.slice(0, 4)}••••••••${value.slice(-4)}`

type TenantFormValues = { name: string; slug: string; description?: string; is_active: boolean }
type SecretDetails = { key: string; key_id: string; endpoint: string; name: string }
type PolicyFormValues = PolicyUpdate
type KeyFormValues = { name: string; owner_username: string; owner_password: string }

export const TenantManagementPage = () => {
  const { data: tenants = [], isLoading, error } = useTenants()
  const [selectedTenant, setSelectedTenant] = useState<Tenant | null>(null)
  const [tenantUsers, setTenantUsers] = useState<TenantUser[]>([])
  const [tenantUsersLoading, setTenantUsersLoading] = useState(false)
  const [userModalOpen, setUserModalOpen] = useState(false)
  const [tenantModalOpen, setTenantModalOpen] = useState(false)
  const [keyModalOpen, setKeyModalOpen] = useState(false)
  const [editingTenant, setEditingTenant] = useState<Tenant | null>(null)
  const [tenantForm] = Form.useForm<TenantFormValues>()
  const [keyForm] = Form.useForm<KeyFormValues>()
  const [tenantUserForm] = Form.useForm<TenantUserCreate>()
  const [policyForm] = Form.useForm<PolicyFormValues>()
  const [policyKey, setPolicyKey] = useState<ApiKeyResponse | null>(null)
  const [secret, setSecret] = useState<SecretDetails | null>(null)
  const [messageApi, messageContext] = message.useMessage()
  const createTenant = useCreateTenant()
  const updateTenant = useUpdateTenant()
  const createKey = useCreateApiKey(selectedTenant?.id ?? '')
  const rotateKey = useRotateApiKey(selectedTenant?.id ?? '')
  const revokeKey = useRevokeApiKey(selectedTenant?.id ?? '')
  const { data: keys = [], isLoading: keysLoading } = useApiKeys(selectedTenant?.id ?? '')
  const { data: activePolicy, isFetching: policyLoading } = useApiKeyPolicy(selectedTenant?.id ?? '', policyKey?.key_id ?? null)
  const savePolicy = useUpdateApiKeyPolicy(selectedTenant?.id ?? '', policyKey?.key_id ?? '')

  useEffect(() => {
    if (selectedTenant && !tenants.some((tenant) => tenant.id === selectedTenant.id)) setSelectedTenant(null)
    else if (selectedTenant) setSelectedTenant(tenants.find((tenant) => tenant.id === selectedTenant.id) ?? selectedTenant)
  }, [tenants, selectedTenant])

  useEffect(() => {
    if (!selectedTenant) {
      setTenantUsers([])
      return
    }
    setTenantUsersLoading(true)
    getAdminTenantUsers(selectedTenant.id)
      .then(setTenantUsers)
      .catch((userError) => messageApi.error(userError instanceof Error ? userError.message : 'Unable to load tenant users'))
      .finally(() => setTenantUsersLoading(false))
  }, [selectedTenant, messageApi])

  useEffect(() => {
    if (activePolicy) policyForm.setFieldsValue({
      block_categories: activePolicy.block_categories,
      review_categories: activePolicy.review_categories,
      redact_categories: activePolicy.redact_categories,
      allowed_categories: activePolicy.allowed_categories,
    })
    else if (policyKey && !policyLoading) policyForm.setFieldsValue({
      block_categories: [], review_categories: [], redact_categories: [], allowed_categories: [],
    })
  }, [activePolicy, policyForm, policyKey, policyLoading])

  if (error) return <Alert type="error" showIcon message="Unable to load tenants" description={error instanceof Error ? error.message : undefined} />

  const openCreateTenant = () => {
    setEditingTenant(null)
    tenantForm.resetFields()
    tenantForm.setFieldsValue({ is_active: true })
    setTenantModalOpen(true)
  }

  const openEditTenant = (tenant: Tenant) => {
    setEditingTenant(tenant)
    tenantForm.setFieldsValue({
      name: tenant.name,
      slug: tenant.slug,
      description: tenant.description ?? '',
      is_active: tenant.is_active,
    })
    setTenantModalOpen(true)
  }

  const submitTenant = async (values: TenantFormValues) => {
    try {
      if (editingTenant) await updateTenant.mutateAsync({ id: editingTenant.id, values })
      else await createTenant.mutateAsync({ name: values.name, slug: values.slug, description: values.description })
      setTenantModalOpen(false)
      messageApi.success(editingTenant ? 'Tenant updated' : 'Tenant created')
    } catch (saveError) {
      messageApi.error(saveError instanceof Error ? saveError.message : 'Unable to save tenant')
    }
  }

  const showSecret = (created: ApiKeyCreatedResponse | { key: string; key_id: string; expires_at: string | null }, name: string) => {
    setSecret({
      key: created.key,
      key_id: created.key_id,
      name,
      endpoint: `${window.location.origin}/api/v1/safety/analyze`,
    })
  }

  const openCreateTenantKey = () => {
    keyForm.resetFields()
    keyForm.setFieldsValue({ name: 'Safety API', owner_username: '', owner_password: '' })
    setKeyModalOpen(true)
  }

  const createTenantKey = async (values: KeyFormValues) => {
    if (!selectedTenant) return
    try {
      const created = await createKey.mutateAsync({
        name: values.name,
        ownerUsername: values.owner_username,
        ownerPassword: values.owner_password,
      })
      setKeyModalOpen(false)
      showSecret(created, created.name)
    } catch (createError) {
      messageApi.error(createError instanceof Error ? createError.message : 'Unable to create API key')
    }
  }

  const rotateTenantKey = async (key: ApiKeyResponse) => {
    if (!selectedTenant) return
    try {
      const rotated = await rotateKey.mutateAsync(key.key_id)
      showSecret(rotated, key.name)
    } catch (rotateError) {
      messageApi.error(rotateError instanceof Error ? rotateError.message : 'Unable to rotate API key')
    }
  }

  const openPolicy = (key: ApiKeyResponse) => {
    setPolicyKey(key)
    policyForm.resetFields()
  }

  const saveKeyPolicy = async (values: PolicyFormValues) => {
    if (!policyKey) return
    try {
      await savePolicy.mutateAsync(values)
      messageApi.success(`Policy saved for ${policyKey.name}`)
    } catch (policyError) {
      messageApi.error(policyError instanceof Error ? policyError.message : 'Unable to save key policy')
    }
  }

  const copyValue = async (value: string) => {
    try {
      await navigator.clipboard.writeText(value)
      messageApi.success('Copied to clipboard')
    } catch {
      messageApi.error('Clipboard access is unavailable')
    }
  }

  const submitTenantUser = async (values: TenantUserCreate) => {
    if (!selectedTenant) return
    try {
      const created = await createAdminTenantUser(selectedTenant.id, values)
      setTenantUsers((current) => [created, ...current])
      setUserModalOpen(false)
      tenantUserForm.resetFields()
      messageApi.success('Tenant user added')
    } catch (userError) {
      messageApi.error(userError instanceof Error ? userError.message : 'Unable to add tenant user')
    }
  }

  return (
    <div className="space-y-6">
      {messageContext}
      <PageHeader
        eyebrow="Platform administration"
        title="Tenant management"
        description="Manage tenant workspaces, integration keys, and the policy assigned to each key."
        actions={<Button type="primary" icon={<PlusOutlined />} onClick={openCreateTenant}>Create tenant</Button>}
      />

      <Card className="surface-card overflow-hidden" styles={{ body: { padding: 0 } }}>
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 px-5 py-4">
          <div>
            <Typography.Title level={3} className="m-0 text-base">Tenant registry</Typography.Title>
            <Typography.Text type="secondary">{tenants.filter((tenant) => tenant.is_active).length} active · {tenants.filter((tenant) => !tenant.is_active).length} inactive</Typography.Text>
          </div>
        </div>
        <Table<Tenant>
          size="middle"
          loading={isLoading}
          dataSource={tenants}
          rowKey="id"
          pagination={{ pageSize: 8, showSizeChanger: false }}
          columns={[
            { title: 'Tenant', dataIndex: 'name', render: (name: string, tenant) => <button className="text-left font-semibold text-slate-800 hover:text-brand-600" onClick={() => setSelectedTenant(tenant)}>{name}<span className="mt-0.5 block font-normal text-slate-500">/{tenant.slug}</span></button> },
            { title: 'Status', dataIndex: 'is_active', width: 120, render: (active: boolean) => <Tag color={active ? 'success' : 'default'}>{active ? 'ACTIVE' : 'INACTIVE'}</Tag> },
            { title: 'Created', dataIndex: 'created_at', width: 140, responsive: ['md'], render: (value: string) => new Date(value).toLocaleDateString() },
            { title: 'Actions', width: 200, render: (_, tenant) => <Space wrap><Button icon={<EditOutlined />} onClick={() => openEditTenant(tenant)}>Edit</Button><Button type={selectedTenant?.id === tenant.id ? 'primary' : 'default'} onClick={() => setSelectedTenant(tenant)}>{selectedTenant?.id === tenant.id ? 'Selected' : 'Manage'}</Button></Space> },
          ]}
        />
      </Card>

      {selectedTenant ? (
        <>
          <Card className="surface-card overflow-hidden" styles={{ body: { padding: 0 } }}>
          <div className="flex flex-wrap items-center justify-between gap-4 border-b border-slate-200 px-5 py-4">
            <div>
              <Typography.Title level={3} className="m-0 text-base">{selectedTenant.name} · API keys</Typography.Title>
              <Typography.Text type="secondary">Policies are attached to individual API keys.</Typography.Text>
            </div>
            <Button type="primary" icon={<KeyOutlined />} disabled={!selectedTenant.is_active} onClick={openCreateTenantKey}>Create API key</Button>
          </div>
          <Table<ApiKeyResponse>
            size="middle"
            loading={keysLoading}
            dataSource={keys}
            rowKey="id"
            pagination={{ pageSize: 6, showSizeChanger: false }}
            scroll={{ x: 760 }}
            columns={[
              { title: 'Key', dataIndex: 'name', width: 200, render: (name: string, key) => <><strong>{name}</strong><span className="mt-1 block font-mono text-xs text-slate-500">{maskValue(key.key_id)}</span></> },
              { title: 'Status', dataIndex: 'is_active', width: 120, render: (active: boolean, key) => <Tag color={active ? 'success' : 'default'}>{active ? 'ACTIVE' : key.revoked_at ? 'REVOKED' : 'INACTIVE'}</Tag> },
              { title: 'Expires', dataIndex: 'expires_at', width: 140, responsive: ['md'], render: (value: string | null) => value ? new Date(value).toLocaleDateString() : 'Never' },
              { title: 'Last used', dataIndex: 'last_used_at', width: 160, responsive: ['lg'], render: (value: string | null) => value ? new Date(value).toLocaleString() : 'Never' },
              { title: 'Actions', fixed: 'right', width: 290, render: (_, key) => <Space wrap>
                <Button size="small" icon={<SettingOutlined />} onClick={() => openPolicy(key)}>Policy</Button>
                <Button size="small" icon={<KeyOutlined />} disabled={!key.is_active || !selectedTenant.is_active} loading={rotateKey.isPending} onClick={() => void rotateTenantKey(key)}>Rotate</Button>
                <Button size="small" danger icon={<DeleteOutlined />} disabled={!key.is_active} loading={revokeKey.isPending} onClick={() => Modal.confirm({ title: 'Revoke API key?', content: `Requests using “${key.name}” will stop working immediately.`, okText: 'Revoke key', okButtonProps: { danger: true }, onOk: async () => { await revokeKey.mutateAsync(key.key_id); messageApi.success('API key revoked') } })}>Revoke</Button>
              </Space> },
            ]}
          />
          </Card>
          <Card className="surface-card overflow-hidden" styles={{ body: { padding: 0 } }}>
          <div className="flex items-center justify-between border-b border-slate-200 px-5 py-4">
            <div>
              <Typography.Title level={3} className="m-0 text-base">Tenant users</Typography.Title>
              <Typography.Text type="secondary">Owners and members with access to this tenant.</Typography.Text>
            </div>
            <Button type="primary" onClick={() => setUserModalOpen(true)}>Add user</Button>
          </div>
          <Table<TenantUser>
            size="middle"
            loading={tenantUsersLoading}
            dataSource={tenantUsers}
            rowKey="id"
            pagination={{ pageSize: 6, showSizeChanger: false }}
            columns={[
              { title: 'User', dataIndex: 'display_name', render: (name: string, user) => <><strong>{name}</strong><span className="mt-1 block text-xs text-slate-500">{user.username}</span></> },
              { title: 'Role', dataIndex: 'role', width: 120, render: (role: string) => <Tag color={role === 'owner' ? 'blue' : 'default'}>{role.toUpperCase()}</Tag> },
              { title: 'Status', dataIndex: 'is_active', width: 120, render: (active: boolean) => <Tag color={active ? 'success' : 'default'}>{active ? 'ACTIVE' : 'INACTIVE'}</Tag> },
            ]}
          />
          </Card>
        </>
      ) : (
        <div className="border-t border-slate-200 py-8 text-center text-sm text-slate-500">Select a tenant to manage its API keys and policies.</div>
      )}

      <Modal title="Add tenant user" open={userModalOpen} onCancel={() => setUserModalOpen(false)} footer={null} destroyOnClose>
        <Form form={tenantUserForm} layout="vertical" onFinish={submitTenantUser}>
          <Form.Item label="Display name" name="display_name" rules={[{ required: true, min: 1, max: 160 }]}><Input /></Form.Item>
          <Form.Item label="Username" name="username" rules={[{ required: true, min: 3, max: 160 }]}><Input /></Form.Item>
          <Form.Item label="Password" name="password" rules={[{ required: true, min: 8, max: 128 }]}><Input.Password /></Form.Item>
          <Form.Item label="Role" name="role" initialValue="member" rules={[{ required: true }]}><Select options={[{ value: 'member', label: 'Member' }, { value: 'owner', label: 'Owner' }]} /></Form.Item>
          <div className="flex justify-end gap-2"><Button onClick={() => setUserModalOpen(false)}>Cancel</Button><Button type="primary" htmlType="submit">Add user</Button></div>
        </Form>
      </Modal>

      <Modal title="Create API key and tenant owner" open={keyModalOpen} onCancel={() => setKeyModalOpen(false)} footer={null} destroyOnClose>
        <Alert className="mb-5" type="info" showIcon message="The owner credential belongs to this API key" description="Use these credentials to sign in to the tenant portal. Other users can be added afterward." />
        <Form form={keyForm} layout="vertical" onFinish={createTenantKey}>
          <Form.Item label="API key name" name="name" rules={[{ required: true, min: 2, max: 160 }]}><Input /></Form.Item>
          <Form.Item label="Owner username" name="owner_username" rules={[{ required: true, min: 3, max: 160 }]}><Input autoComplete="username" /></Form.Item>
          <Form.Item label="Owner password" name="owner_password" rules={[{ required: true, min: 8, max: 128 }]}><Input.Password autoComplete="new-password" /></Form.Item>
          <div className="flex justify-end gap-2"><Button onClick={() => setKeyModalOpen(false)}>Cancel</Button><Button type="primary" htmlType="submit" loading={createKey.isPending}>Create API key</Button></div>
        </Form>
      </Modal>

      <Modal title={editingTenant ? 'Edit tenant' : 'Create tenant'} open={tenantModalOpen} onCancel={() => setTenantModalOpen(false)} footer={null} destroyOnClose>
        <Form form={tenantForm} layout="vertical" onFinish={submitTenant}>
          <Form.Item label="Tenant name" name="name" rules={[{ required: true, min: 2, max: 160 }]}><Input placeholder="Northstar Support" /></Form.Item>
          <Form.Item label="Slug" name="slug" extra="Used as a stable workspace identifier in URLs and integrations." rules={[{ required: true, min: 2, max: 160 }, { pattern: /^[a-z0-9]+(?:-[a-z0-9]+)*$/, message: 'Use lowercase letters, numbers, and single hyphens.' }]}><Input addonBefore="/" placeholder="northstar-support" /></Form.Item>
          <Form.Item label="Description" name="description"><Input.TextArea rows={3} maxLength={2000} showCount /></Form.Item>
          {editingTenant ? <Form.Item label="Tenant status" name="is_active" rules={[{ required: true }]}><Select options={[{ value: true, label: 'Active: keys may authenticate' }, { value: false, label: 'Inactive: all keys blocked' }]} /></Form.Item> : null}
          <div className="flex justify-end gap-2"><Button onClick={() => setTenantModalOpen(false)}>Cancel</Button><Button type="primary" htmlType="submit" loading={createTenant.isPending || updateTenant.isPending}>{editingTenant ? 'Save changes' : 'Create tenant'}</Button></div>
        </Form>
      </Modal>

      <Modal title={`Policy · ${policyKey?.name ?? ''}`} open={Boolean(policyKey)} onCancel={() => setPolicyKey(null)} footer={null} destroyOnClose>
        <Alert className="mb-5" type="info" showIcon message={activePolicy ? `Active version ${activePolicy.version}` : 'No policy is configured for this key yet'} description="Choose classifier categories to block, review, redact, or allow for requests authenticated by this key." />
        <Form form={policyForm} layout="vertical" onFinish={saveKeyPolicy}>
          <Form.Item label="Block" name="block_categories"><Select mode="multiple" options={categoryOptions} placeholder="Select categories" /></Form.Item>
          <Form.Item label="Require review" name="review_categories"><Select mode="multiple" options={categoryOptions} placeholder="Select categories" /></Form.Item>
          <Form.Item label="Redact" name="redact_categories"><Select mode="multiple" options={categoryOptions} placeholder="Select categories" /></Form.Item>
          <Form.Item label="Allow" name="allowed_categories"><Select mode="multiple" options={categoryOptions} placeholder="Select categories" /></Form.Item>
          <div className="flex justify-end gap-2"><Button onClick={() => setPolicyKey(null)}>Close</Button><Button type="primary" htmlType="submit" loading={savePolicy.isPending || policyLoading}>Save policy</Button></div>
        </Form>
      </Modal>

      <Modal title="API key secret" open={Boolean(secret)} onCancel={() => setSecret(null)} footer={<Button type="primary" onClick={() => setSecret(null)}>Done</Button>}>
        <Alert type="warning" showIcon message="This secret is shown once" description="Copy it now and store it in your secrets manager. Closing this dialog permanently hides the full key." />
        <Descriptions className="mt-5" column={1} size="small">
          <Descriptions.Item label="Key name">{secret?.name}</Descriptions.Item>
          <Descriptions.Item label="Key ID">{secret?.key_id}</Descriptions.Item>
          <Descriptions.Item label="Endpoint"><Space><Typography.Text copyable={{ text: secret?.endpoint ?? '' }}>{secret?.endpoint}</Typography.Text><Button aria-label="Copy endpoint" icon={<CopyOutlined />} onClick={() => void copyValue(secret?.endpoint ?? '')} /></Space></Descriptions.Item>
          <Descriptions.Item label="API key"><Space><Typography.Text code copyable={{ text: secret?.key ?? '' }}>{secret?.key}</Typography.Text><Button aria-label="Copy API key" icon={<CopyOutlined />} onClick={() => void copyValue(secret?.key ?? '')} /></Space></Descriptions.Item>
        </Descriptions>
        <Alert className="mt-3" type="info" message="Send the key in the X-API-Key request header." />
      </Modal>
    </div>
  )
}
