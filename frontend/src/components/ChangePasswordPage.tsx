// frontend/src/components/ChangePasswordPage.tsx

import { useState } from 'react'
import type { FormEvent } from 'react'
import { useNavigate } from 'react-router-dom'
import { useAuth } from '../useAuth'

const roleDestinations = {
  CITIZEN: '/citizen',
  OFFICER: '/officer',
  SUPERVISOR: '/supervisor',
  ADMINISTRATOR: '/administrator',
} as const

function ChangePasswordPage() {
  const {
    accessToken,
    user,
    completePasswordChange,
    logout,
  } = useAuth()

  const navigate = useNavigate()

  const [currentPassword, setCurrentPassword] = useState('')
  const [newPassword, setNewPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')
  const [error, setError] = useState('')
  const [isSubmitting, setIsSubmitting] = useState(false)

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setError('')

    if (newPassword.length < 12 || newPassword.length > 128) {
      setError('Your new password must contain between 12 and 128 characters.')
      return
    }

    if (newPassword !== confirmPassword) {
      setError('The new password and confirmation do not match.')
      return
    }

    if (newPassword === currentPassword) {
      setError('Your new password must be different from your current password.')
      return
    }

    if (!accessToken || !user) {
      setError('Your session is unavailable. Please sign in again.')
      return
    }

    setIsSubmitting(true)

    try {
      const response = await fetch('/api/auth/change-password', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${accessToken}`,
        },
        body: JSON.stringify({
          current_password: currentPassword,
          new_password: newPassword,
        }),
      })

      if (!response.ok) {
        let message = 'The password could not be changed. Please try again.'

        try {
          const data: { detail?: unknown } = await response.json()

          if (typeof data.detail === 'string') {
            message = data.detail
          }
        } catch {
          // Keep the generic error if the server response is not JSON.
        }

        setError(message)
        return
      }

      completePasswordChange()

      navigate(roleDestinations[user.role], {
        replace: true,
      })
    } catch {
      setError(
        'Unable to connect to IPOS. Check that the backend is running and try again.',
      )
    } finally {
      setIsSubmitting(false)
    }
  }

  function handleLogout() {
    logout()
    navigate('/', { replace: true })
  }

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
          onClick={handleLogout}
        >
          Sign out
        </button>
      </header>

      <section className="workspace-content">
        <p className="workspace-eyebrow">ACCOUNT SECURITY</p>
        <h1>Change your password</h1>

        <p className="workspace-description">
          Your account requires a password change before you can access
          the IPOS workspace. Choose a new password that you have not
          used for this account.
        </p>

        <div className="sign-in-card" style={{ maxWidth: '520px' }}>
          <h3>Set a new password</h3>
          <p>
            Your new password must contain between 12 and 128 characters.
            You may use letters, numbers, spaces and symbols.
          </p>

          <form onSubmit={handleSubmit}>
            <label htmlFor="current-password">
              Current temporary password
            </label>
            <input
              id="current-password"
              type="password"
              autoComplete="current-password"
              value={currentPassword}
              onChange={(event) => setCurrentPassword(event.target.value)}
              maxLength={128}
              required
            />

            <label htmlFor="new-password">
              New password
            </label>
            <input
              id="new-password"
              type="password"
              autoComplete="new-password"
              value={newPassword}
              onChange={(event) => setNewPassword(event.target.value)}
              minLength={12}
              maxLength={128}
              required
            />

            <label htmlFor="confirm-password">
              Confirm new password
            </label>
            <input
              id="confirm-password"
              type="password"
              autoComplete="new-password"
              value={confirmPassword}
              onChange={(event) => setConfirmPassword(event.target.value)}
              minLength={12}
              maxLength={128}
              required
            />

            {error && (
              <p className="form-feedback form-error" role="alert">
                {error}
              </p>
            )}

            <button
              className="button button-navy"
              type="submit"
              disabled={isSubmitting}
            >
              {isSubmitting ? 'Updating password...' : 'Update password'}
            </button>
          </form>

          <span className="form-note">
            Your password is securely stored using Argon2 hashing.
          </span>
        </div>
      </section>

      <footer className="workspace-footer">
        © 2026 Integrated Police Operations System · Lesotho Mounted Police Service
      </footer>
    </main>
  )
}

export default ChangePasswordPage
