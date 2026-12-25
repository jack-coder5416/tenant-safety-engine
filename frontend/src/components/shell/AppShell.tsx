import { useEffect, useState, type ReactNode } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'
import { Layout, Menu, Button, Avatar, Dropdown, Space, Typography, Drawer } from 'antd'
import { LayoutDashboard, FileSearch, KeyRound, LogOut, Menu as MenuIcon, ShieldCheck, FlaskConical } from 'lucide-react'

import { useAuth } from '../../core/auth/useAuth'

type AppShellProps = {
  children: ReactNode
  admin?: boolean
}

const tenantMenu = [
  { key: '/app', label: 'Overview', icon: LayoutDashboard },
  { key: '/app/analyzer', label: 'Safety analyzer', icon: ShieldCheck },
  { key: '/app/history', label: 'Request history', icon: FileSearch },
  { key: '/app/settings', label: 'API keys & policy', icon: KeyRound },
]

const adminMenu = [
  { key: '/admin', label: 'Overview', icon: LayoutDashboard },
  { key: '/admin/tenants', label: 'Tenants', icon: ShieldCheck },
  { key: '/admin/benchmark', label: 'Red Team benchmark', icon: FlaskConical },
]

export const AppShell = ({ children, admin = false }: AppShellProps) => {
  const [collapsed, setCollapsed] = useState(false)
  const [mobileOpen, setMobileOpen] = useState(false)
  const { session, logout } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const menu = admin ? adminMenu : tenantMenu
  const selectedKey = [...menu].sort((left, right) => right.key.length - left.key.length)
    .find((item) => location.pathname === item.key || location.pathname.startsWith(`${item.key}/`))?.key ?? menu[0]?.key ?? ''

  useEffect(() => {
    setCollapsed(false)
  }, [location.pathname])

  const navigateTo = (key: string) => {
    navigate(key)
    setMobileOpen(false)
  }

  const handleLogout = async () => {
    await logout()
    navigate('/login')
  }

  const userMenu = (
    <Dropdown
      menu={{
        items: [
          { key: 'profile', label: session?.username ?? session?.tenant_name ?? 'Account' },
          { key: 'logout', label: 'Sign out', icon: <LogOut size={16} />, onClick: handleLogout },
        ],
      }}
    >
      <Button className="focus-ring flex items-center gap-2 rounded-xl bg-transparent p-2 text-left hover:bg-slate-100" type="text">
        <Avatar size="small" className="bg-gradient-to-br from-brand-500 to-indigo-600 text-white">
          {(session?.tenant_name ?? session?.username ?? 'S').slice(0, 1).toUpperCase()}
        </Avatar>
        <span className="hidden sm:inline">{session?.tenant_name ?? session?.username ?? 'Safety user'}</span>
      </Button>
    </Dropdown>
  )

  return (
    <Layout className="min-h-screen bg-slate-50">
      <Layout.Sider
        collapsed={collapsed}
        onCollapse={setCollapsed}
        collapsible
        width={256}
        collapsedWidth={80}
        className="fixed inset-y-0 left-0 z-40 hidden border-r border-slate-200 bg-[#101828] lg:block"
        theme="dark"
      >
        <div className="flex h-full flex-col px-4 py-6">
          <div className="mb-8 flex items-center gap-3 px-2">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-brand-500 to-indigo-600 shadow-glow">
              <ShieldCheck className="text-xl text-white" />
            </div>
            {!collapsed ? (
              <div>
                <Typography.Text className="block text-base font-bold text-white">Safety Console</Typography.Text>
                <Typography.Text className="text-[11px] uppercase tracking-[0.16em] text-slate-400">{admin ? 'Super admin' : 'Tenant workspace'}</Typography.Text>
              </div>
            ) : null}
          </div>
          <Menu
            theme="dark"
            mode="vertical"
            selectable
            selectedKeys={[selectedKey]}
            onClick={({ key }) => navigateTo(key)}
            items={menu.map((item) => ({
              key: item.key,
              icon: <item.icon />,
              label: item.label,
            }))}
          />
          <div className="mt-auto rounded-2xl border border-white/10 bg-white/[0.05] p-4">
            <div className="mb-2 flex items-center gap-2 text-xs font-semibold text-white">
              <span className="h-2 w-2 rounded-full bg-emerald-400 shadow-[0_0_0_4px_rgba(52,211,153,0.13)]" />
              Backend connected
            </div>
            <p className="text-[11px] leading-5 text-slate-400">Secure session active</p>
          </div>
        </div>
      </Layout.Sider>

      <Layout className={`min-h-screen transition-[margin] duration-200 ${collapsed ? 'lg:ml-20' : 'lg:ml-64'}`}>
        <Layout.Header className="sticky top-0 z-30 flex h-16 items-center justify-between border-b border-slate-200/80 bg-white/90 px-5 backdrop-blur-xl">
          <div className="flex items-center gap-3">
            <Button className="lg:hidden" type="text" icon={<MenuIcon />} onClick={() => setMobileOpen(true)} aria-label="Open navigation" />
            <Button className="hidden lg:inline-flex" type="text" icon={<MenuIcon size={18} />} onClick={() => setCollapsed((current) => !current)} aria-label={collapsed ? 'Expand navigation' : 'Collapse navigation'} />
            <Typography.Text className="hidden text-sm font-semibold text-slate-500 sm:block">
              {admin ? 'Administration center' : `${session?.tenant_name ?? 'Tenant'} workspace`}
            </Typography.Text>
          </div>
          <Space>{userMenu}</Space>
        </Layout.Header>
        <Layout.Content className="p-5 sm:p-7 lg:p-8">{children}</Layout.Content>
      </Layout>
      <Drawer title={<span className="font-bold">{admin ? 'Administration' : 'Tenant workspace'}</span>} placement="left" width={280} open={mobileOpen} onClose={() => setMobileOpen(false)}>
        <Menu
          mode="inline"
          selectedKeys={[selectedKey]}
          onClick={({ key }) => navigateTo(key)}
          items={menu.map((item) => ({ key: item.key, icon: <item.icon size={18} />, label: item.label }))}
        />
      </Drawer>
    </Layout>
  )
}
