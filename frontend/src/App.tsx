// frontend/src/App.tsx

import { Navigate, Route, Routes, useLocation } from 'react-router-dom'
import type { ReactNode } from 'react'

import HomePage from './HomePage'
import CitizenWorkspace from './components/CitizenWorkspace'
import OfficerWorkspace from './components/OfficerWorkspace'
import ChangePasswordPage from './components/ChangePasswordPage'

import { useAuth } from './useAuth'
import type { UserRole } from './authTypes'

import './App.css'

const rolePaths: Record<UserRole, string> = {
  CITIZEN: '/citizen',
  OFFICER: '/officer',
  SUPERVISOR: '/supervisor',
  ADMINISTRATOR: '/administrator',
}

const workspaceDetails: Record<
  UserRole,
  { title: string; description: string; subtitle: string }
> = {
  CITIZEN: {
    title: 'Citizen Workspace',
    subtitle: 'CITIZEN SERVICES',
    description:
      'Access the services and information made available to your citizen account.',
  },
  OFFICER: {
    title: 'Officer Workspace',
    subtitle: 'POLICE OPERATIONS',
    description:
      'Your officer workspace. Operational tools will be made available here as they are implemented.',
  },
  SUPERVISOR: {
    title: 'Supervisor Workspace',
    subtitle: 'OPERATIONAL OVERSIGHT',
    description:
      'Your supervisor workspace. Oversight tools will be made available here as they are implemented.',
  },
  ADMINISTRATOR: {
    title: 'Administrator Workspace',
    subtitle: 'SYSTEM ADMINISTRATION',
    description:
      'Your administrator workspace. System management tools will be made available here as they are implemented.',
  },
}

function HomeRoute() {
  const { user, mustChangePassword } = useAuth()

  if (user) {
    if (mustChangePassword) {
      return <Navigate to="/change-password" replace />
    }

    return <Navigate to={rolePaths[user.role]} replace />
  }

  return <HomePage />
}

function PasswordChangeRoute() {
  const { accessToken, user, mustChangePassword } = useAuth()

  if (!accessToken || !user) {
    return <Navigate to="/" replace />
  }

  if (!mustChangePassword) {
    return <Navigate to={rolePaths[user.role]} replace />
  }

  return <ChangePasswordPage />
}

function ProtectedRoute({
  role,
  children,
}: {
  role: UserRole
  children: ReactNode
}) {
  const { accessToken, user, mustChangePassword } = useAuth()
  const location = useLocation()

  if (!accessToken || !user) {
    return (
      <Navigate
        to="/"
        replace
        state={{ from: location.pathname }}
      />
    )
  }

  if (mustChangePassword) {
    return <Navigate to="/change-password" replace />
  }

  if (user.role !== role) {
    return <Navigate to={rolePaths[user.role]} replace />
  }

  return children
}

function WorkspacePage({ role }: { role: UserRole }) {
  const { user, logout } = useAuth()
  const details = workspaceDetails[role]

  return (
    <main className="workspace-page">
      <header className="workspace-header">
        <a className="workspace-brand" href="/" aria-label="IPOS home">
          <img
            src="/images/lmps-crest.png"
            alt="Lesotho Mounted Police Service crest"
          />
          <span>
            <strong>POLICE OPERATIONS</strong>
            <small>INTEGRATED OPERATIONS SYSTEM</small>
          </span>
        </a>

        <button
          className="workspace-logout"
          type="button"
          onClick={logout}
        >
          Sign out
        </button>
      </header>

      <section className="workspace-content">
        <p className="workspace-eyebrow">{details.subtitle}</p>
        <h1>{details.title}</h1>
        <p className="workspace-description">{details.description}</p>

        <section className="workspace-account" aria-label="Account information">
          <h2>Signed-in account</h2>
          <dl>
            <div>
              <dt>Email address</dt>
              <dd>{user?.email}</dd>
            </div>
            <div>
              <dt>Account role</dt>
              <dd>{role}</dd>
            </div>
            <div>
              <dt>Account ID</dt>
              <dd>{user?.account_id}</dd>
            </div>
          </dl>
        </section>

        <p className="workspace-notice">
          This workspace is protected by IPOS role-based access control.
        </p>
      </section>

      <footer className="workspace-footer">
        © 2026 Integrated Police Operations System · Lesotho Mounted Police Service
      </footer>
    </main>
  )
}

function App() {
  return (
    <Routes>
      <Route path="/" element={<HomeRoute />} />

      <Route
        path="/change-password"
        element={<PasswordChangeRoute />}
      />

      <Route
        path="/citizen"
        element={
          <ProtectedRoute role="CITIZEN">
            <CitizenWorkspace />
          </ProtectedRoute>
        }
      />

      <Route
        path="/officer"
        element={
          <ProtectedRoute role="OFFICER">
            <OfficerWorkspace />
          </ProtectedRoute>
        }
      />

      <Route
        path="/supervisor"
        element={
          <ProtectedRoute role="SUPERVISOR">
            <WorkspacePage role="SUPERVISOR" />
          </ProtectedRoute>
        }
      />

      <Route
        path="/administrator"
        element={
          <ProtectedRoute role="ADMINISTRATOR">
            <WorkspacePage role="ADMINISTRATOR" />
          </ProtectedRoute>
        }
      />

      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}

export default App
