// frontend/src/AuthProvider.tsx

import { useMemo, useState } from 'react'
import type { ReactNode } from 'react'
import { AuthContext } from './AuthContext'
import type { UserProfile } from './authTypes'

export function AuthProvider({ children }: { children: ReactNode }) {
  const [accessToken, setAccessToken] = useState<string | null>(null)
  const [user, setUser] = useState<UserProfile | null>(null)
  const [mustChangePassword, setMustChangePassword] = useState(false)

  const value = useMemo(
    () => ({
      accessToken,
      user,
      mustChangePassword,

      login: (
        token: string,
        profile: UserProfile,
        passwordChangeRequired: boolean,
      ) => {
        setAccessToken(token)
        setUser(profile)
        setMustChangePassword(passwordChangeRequired)
      },

      completePasswordChange: () => {
        setMustChangePassword(false)
      },

      logout: () => {
        setAccessToken(null)
        setUser(null)
        setMustChangePassword(false)
      },
    }),
    [accessToken, user, mustChangePassword],
  )

  return (
    <AuthContext.Provider value={value}>
      {children}
    </AuthContext.Provider>
  )
}
