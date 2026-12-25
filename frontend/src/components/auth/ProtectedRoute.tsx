import type { ReactNode } from 'react'
import { Navigate, useLocation } from 'react-router-dom'

import { useAuth } from '../../core/auth/useAuth'
import { hasRole } from '../../core/auth/roles'
import type { UserRole } from '../../types/api'
import { PageLoader } from '../ui/PageLoader'

export const ProtectedRoute = ({ children, role }: { children: ReactNode; role?: UserRole }) => {
  const { session, isLoading } = useAuth()
  const location = useLocation()

  if (isLoading) {
    return <PageLoader />
  }

  if (!session) {
    return <Navigate to="/login" replace state={{ from: location }} />
  }

  if (role && !hasRole(role, session)) {
    return <Navigate to={role === 'tenant' ? '/admin' : '/app'} replace />
  }

  return children
}
