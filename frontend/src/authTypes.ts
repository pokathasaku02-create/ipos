// frontend/src/authTypes.ts

export type UserRole =
  | 'CITIZEN'
  | 'OFFICER'
  | 'SUPERVISOR'
  | 'ADMINISTRATOR'

export interface UserProfile {
  account_id: number
  person_id: number
  email: string
  role: UserRole
}

export interface AuthContextValue {
  accessToken: string | null
  user: UserProfile | null
  mustChangePassword: boolean
  login: (
    token: string,
    profile: UserProfile,
    mustChangePassword: boolean,
  ) => void
  completePasswordChange: () => void
  logout: () => void
}
