import { useState } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'
import { Alert, Button, Form, Input, Radio, Space, Typography } from 'antd'
import { KeyRound, LockKeyhole, ShieldCheck, UserRound } from 'lucide-react'

import { useAuth } from '../core/auth/useAuth'
import type { UserRole } from '../types/api'

export const LoginPage = () => {
  const [role, setRole] = useState<UserRole>('tenant')
  const [tenantLoginMethod, setTenantLoginMethod] = useState<'credentials' | 'api-key'>('credentials')
  const [apiKey, setApiKey] = useState('')
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [submitting, setSubmitting] = useState(false)
  const { login } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()

  const handleSubmit = async () => {
    setError(null)
    setSubmitting(true)
    try {
      if (role === 'tenant') {
        if (tenantLoginMethod === 'api-key') {
          await login(apiKey, 'tenant')
        } else {
          await login(username, password, role)
        }
      } else {
        await login(username, password, role)
      }
      const destination = (location.state as { from?: { pathname?: string } } | undefined)?.from?.pathname ?? (role === 'admin' ? '/admin' : '/app')
      navigate(destination, { replace: true })
    } catch (loginError) {
      setError(loginError instanceof Error ? loginError.message : 'Unable to sign in')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <main className="relative min-h-screen overflow-hidden bg-[#f5f7fb] px-5 py-12">
      <div className="absolute -left-32 -top-32 h-96 w-96 rounded-full bg-brand-100 blur-3xl" />
      <div className="absolute -bottom-40 -right-24 h-[28rem] w-[28rem] rounded-full bg-indigo-100 blur-3xl" />
      <div className="relative mx-auto grid min-h-[calc(100vh-6rem)] max-w-6xl items-center gap-14 lg:grid-cols-[1.05fr_0.95fr]">
        <section className="hidden lg:block">
          <div className="mb-8 inline-flex items-center gap-2 rounded-full border border-brand-100 bg-white px-4 py-2 text-xs font-bold uppercase tracking-[0.18em] text-brand-600 shadow-sm">
            <ShieldCheck /> Tenant-safe intelligence
          </div>
          <Typography.Title level={1} className="max-w-xl text-5xl font-bold leading-[1.08] text-ink">
            Make safety decisions with <span className="text-brand-600">clearer context.</span>
          </Typography.Title>
          <Typography.Paragraph className="mt-6 max-w-lg text-lg leading-8 text-slate-500">
            Review, classify, and govern AI requests from one secure workspace built for modern teams.
          </Typography.Paragraph>
          <div className="mt-12 grid max-w-lg grid-cols-3 gap-4">
            {['Policy-aware', 'Tenant-scoped', 'Auditable'].map((item) => (
              <div key={item} className="rounded-2xl border border-white/80 bg-white/70 p-4 shadow-sm backdrop-blur">
                <div className="mb-3 h-1.5 w-8 rounded-full bg-gradient-to-r from-brand-500 to-indigo-500" />
                <p className="text-sm font-semibold text-slate-700">{item}</p>
              </div>
            ))}
          </div>
        </section>

        <section className="mx-auto w-full max-w-md">
          <div className="surface-card rounded-[28px] p-7 shadow-panel sm:p-9">
            <div className="mb-8 flex items-center gap-3">
              <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-gradient-to-br from-brand-500 to-indigo-600 text-white shadow-glow">
                <ShieldCheck className="text-2xl" />
              </div>
              <div>
                <Typography.Title level={3} className="m-0 text-xl font-bold text-ink">Welcome back</Typography.Title>
                <Typography.Text className="text-sm text-slate-500">Sign in to your safety workspace</Typography.Text>
              </div>
            </div>

            <Form onFinish={handleSubmit} layout="vertical" className="space-y-5">
              <Form.Item label="Access type">
                <Radio.Group
                  value={role}
                  onChange={(event) => {
                    setRole(event.target.value as UserRole)
                    setError(null)
                  }}
                >
                  <Radio value="tenant">Tenant API key</Radio>
                  <Radio value="admin">Administrator</Radio>
                </Radio.Group>
              </Form.Item>
              {role === 'tenant' ? (
                <>
                  <Form.Item label="Tenant sign-in method">
                    <Radio.Group
                      value={tenantLoginMethod}
                      onChange={(event) => {
                        setTenantLoginMethod(event.target.value)
                        setError(null)
                      }}
                    >
                      <Radio value="credentials">Username and password</Radio>
                      <Radio value="api-key">API key</Radio>
                    </Radio.Group>
                  </Form.Item>
                  {tenantLoginMethod === 'api-key' ? (
                    <Form.Item label="API key" required>
                      <Input.Password
                        autoComplete="off"
                        value={apiKey}
                        onChange={(event) => setApiKey(event.target.value)}
                        placeholder="Paste your API key"
                        className="rounded-xl"
                        prefix={<KeyRound size={16} />}
                        required
                      />
                    </Form.Item>
                  ) : (
                    <>
                      <Form.Item label="Username" required>
                        <Input
                          autoComplete="username"
                          value={username}
                          onChange={(event) => setUsername(event.target.value)}
                          placeholder="Enter your tenant username"
                          className="rounded-xl"
                          prefix={<UserRound size={16} />}
                          required
                        />
                      </Form.Item>
                      <Form.Item label="Password" required>
                        <Input.Password
                          autoComplete="current-password"
                          value={password}
                          onChange={(event) => setPassword(event.target.value)}
                          placeholder="Enter your password"
                          className="rounded-xl"
                          prefix={<LockKeyhole size={16} />}
                          required
                        />
                      </Form.Item>
                    </>
                  )}
                </>
              ) : (
                <>
                  <Form.Item label="Username" required>
                    <Input
                      autoComplete="username"
                      value={username}
                      onChange={(event) => setUsername(event.target.value)}
                      placeholder="Enter your username"
                      className="rounded-xl"
                      prefix={<UserRound size={16} />}
                      required
                    />
                  </Form.Item>
                  <Form.Item label="Password" required>
                    <Input.Password
                      autoComplete="current-password"
                      value={password}
                      onChange={(event) => setPassword(event.target.value)}
                      placeholder="Enter your password"
                      className="rounded-xl"
                      prefix={<LockKeyhole size={16} />}
                      required
                    />
                  </Form.Item>
                </>
              )}
              {error ? <Alert type="error" message={error} showIcon /> : null}
              <Button htmlType="submit" loading={submitting} type="primary" className="h-11 w-full rounded-xl bg-brand-600 shadow-glow" size="large">
                Sign in securely
              </Button>
            </Form>
            <Space className="mt-6 justify-center text-xs text-slate-400">
              <span>Protected by HTTPS</span><span>•</span><span>Session cookies</span><span>•</span><span>Role-based access</span>
            </Space>
          </div>
        </section>
      </div>
    </main>
  )
}
