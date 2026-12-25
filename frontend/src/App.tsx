import { Navigate, Route, Routes } from 'react-router-dom'

import { AuthProvider } from './core/auth/AuthContext'
import { ProtectedRoute } from './components/auth/ProtectedRoute'
import { AppShell } from './components/shell/AppShell'
import { LoginPage } from './pages/LoginPage'
import { TenantDashboardPage } from './pages/TenantDashboardPage'
import { AnalyzerPage } from './pages/AnalyzerPage'
import { RequestHistoryPage } from './pages/RequestHistoryPage'
import { SettingsPage } from './pages/SettingsPage'
import { AdminDashboardPage } from './pages/AdminDashboardPage'
import { TenantManagementPage } from './pages/TenantManagementPage'
import { RedTeamBenchmarkPage } from './pages/RedTeamBenchmarkPage'

const App = () => (
  <AuthProvider>
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route path="/app" element={<ProtectedRoute role="tenant"><AppShell><TenantDashboardPage /></AppShell></ProtectedRoute>} />
      <Route path="/app/analyzer" element={<ProtectedRoute role="tenant"><AppShell><AnalyzerPage /></AppShell></ProtectedRoute>} />
      <Route path="/app/history" element={<ProtectedRoute role="tenant"><AppShell><RequestHistoryPage /></AppShell></ProtectedRoute>} />
      <Route path="/app/settings" element={<ProtectedRoute role="tenant"><AppShell><SettingsPage /></AppShell></ProtectedRoute>} />
      <Route path="/admin" element={<ProtectedRoute role="admin"><AppShell admin><AdminDashboardPage /></AppShell></ProtectedRoute>} />
      <Route path="/admin/tenants" element={<ProtectedRoute role="admin"><AppShell admin><TenantManagementPage /></AppShell></ProtectedRoute>} />
      <Route path="/admin/benchmark" element={<ProtectedRoute role="admin"><AppShell admin><RedTeamBenchmarkPage /></AppShell></ProtectedRoute>} />
      <Route path="*" element={<Navigate to="/app" replace />} />
    </Routes>
  </AuthProvider>
)

export default App
