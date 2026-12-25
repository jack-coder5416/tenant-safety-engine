import { createContext } from 'react'

import type { AuthSession } from '../../types/api'

export type AuthContextValue = {
  session: AuthSession | null
  isLoading: boolean
  isAuthenticated: boolean
  login: {
    (credential: string, passwordOrRole: string, role?: 'tenant'): Promise<void>
    (username: string, password: string, role: 'admin'): Promise<void>
  }
  logout: () => Promise<void>
}

export const AuthContext = createContext<AuthContextValue | undefined>(undefined)
