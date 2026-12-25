import type { AuthSession, UserRole } from '../../types/api'

export const hasRole = (role: UserRole, session: AuthSession | null): boolean => Boolean(session?.role === role)
