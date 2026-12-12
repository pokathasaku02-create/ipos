import { useCallback, useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import { useAuth } from '../useAuth'

type WorkspaceSection = 'dashboard' | 'report' | 'reports' | 'alerts' | 'stations'

interface CitizenReport {
  report_id: number
  report_reference: string
  source_type: string
  report_title: string
  description: string
  incident_datetime: string | null
  incident_location: string | null
  status: string
  rejection_reason: string | null
  created_at: string
  updated_at: string
}

const navigation: {
  id: WorkspaceSection
  number: string
  label: string
}[] = [
  { id: 'dashboard', number: '01', label: 'Dashboard' },
  { id: 'report', number: '02', label: 'Report an incident' },
  { id: 'reports', number: '03', label: 'My reports' },
  { id: 'alerts', number: '04', label: 'Public alerts' },
  { id: 'stations', number: '05', label: 'Police stations' },
]

function formatDate(value: string) {
  const date = new Date(value)

  if (Number.isNaN(date.getTime())) {
    return 'Date unavailable'
  }

  return new Intl.DateTimeFormat('en-GB', {
    dateStyle: 'medium',
    timeStyle: 'short',
  }).format(date)
}

function formatStatus(status: string) {
  return status.replaceAll('_', ' ').toLowerCase().replace(
    /\b\w/g,
    (character) => character.toUpperCase(),
  )
}

function CitizenWorkspace() {
  const { user, accessToken, logout } = useAuth()

  const [section, setSection] = useState<WorkspaceSection>('dashboard')
  const [reports, setReports] = useState<CitizenReport[]>([])
  const [reportsLoading, setReportsLoading] = useState(false)
  const [reportsError, setReportsError] = useState('')
  const [formSubmitting, setFormSubmitting] = useState(false)
  const [formError, setFormError] = useState('')
  const [successMessage, setSuccessMessage] = useState('')

  const [reportTitle, setReportTitle] = useState('')
  const [description, setDescription] = useState('')
  const [incidentLocation, setIncidentLocation] = useState('')
  const [incidentDateTime, setIncidentDateTime] = useState('')

  const loadReports = useCallback(async () => {
    if (!accessToken) return

    setReportsLoading(true)
    setReportsError('')

    try {
      const response = await fetch('/api/reports/mine', {
        headers: {
          Authorization: `Bearer ${accessToken}`,
        },
      })

      if (response.status === 401) {
        logout()
        return
      }

      if (!response.ok) {
        setReportsError('Your reports could not be loaded. Please try again.')
        return
      }

      const data: unknown = await response.json()

      if (!Array.isArray(data)) {
        setReportsError('The server returned an unexpected reports response.')
        return
      }

      setReports(data as CitizenReport[])
    } catch {
      setReportsError(
        'Unable to connect to IPOS. Check that the backend is running.',
      )
    } finally {
      setReportsLoading(false)
    }
  }, [accessToken, logout])

  useEffect(() => {
    void Promise.resolve().then(() => loadReports())
  }, [loadReports])

  async function handleReportSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()

    if (!accessToken) {
      setFormError('Your session has expired. Please sign in again.')
      return
    }

    setFormSubmitting(true)
    setFormError('')
    setSuccessMessage('')

    const payload = {
      report_title: reportTitle.trim(),
      description: description.trim(),
      ...(incidentLocation.trim()
        ? { incident_location: incidentLocation.trim() }
        : {}),
      ...(incidentDateTime
        ? { incident_datetime: new Date(incidentDateTime).toISOString() }
        : {}),
    }

    try {
      const response = await fetch('/api/reports/citizen', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${accessToken}`,
        },
        body: JSON.stringify(payload),
      })

      if (response.status === 401) {
        logout()
        return
      }

      if (!response.ok) {
        const errorData: { detail?: unknown } = await response.json().catch(
          () => ({}),
        )

        setFormError(
          typeof errorData.detail === 'string'
            ? errorData.detail
            : 'Your report could not be submitted. Please check the details and try again.',
        )
        return
      }

      const submittedReport: CitizenReport = await response.json()

      setSuccessMessage(
        `Your report was submitted successfully. Reference: ${submittedReport.report_reference}`,
      )

      setReportTitle('')
      setDescription('')
      setIncidentLocation('')
      setIncidentDateTime('')

      await loadReports()
      setSection('reports')
    } catch {
      setFormError(
        'Unable to connect to IPOS. Check that the backend is running and try again.',
      )
    } finally {
      setFormSubmitting(false)
    }
  }

  function selectSection(nextSection: WorkspaceSection) {
    setSection(nextSection)
    setFormError('')
    setSuccessMessage('')

    if (nextSection === 'reports') {
      void loadReports()
    }
  }

  return (
    <main className="citizen-workspace">
      <header className="citizen-header">
        <a className="citizen-brand" href="/" aria-label="IPOS home">
          <img
            src="/images/lmps-crest.png"
            alt="Lesotho Mounted Police Service crest"
          />
          <span>
            <strong>POLICE OPERATIONS</strong>
            <small>INTEGRATED OPERATIONS SYSTEM</small>
          </span>
        </a>

        <div className="citizen-header-account">
          <div className="citizen-user">
            <span className="citizen-user-avatar" aria-hidden="true">
              {user?.email.charAt(0).toUpperCase() ?? 'C'}
            </span>
            <span>
              <strong>Citizen account</strong>
              <small>{user?.email}</small>
            </span>
          </div>

          <button
            className="citizen-logout"
            type="button"
            onClick={logout}
          >
            Sign out
          </button>
        </div>
      </header>

      <div className="citizen-layout">
        <aside className="citizen-sidebar">
          <div className="citizen-sidebar-heading">
            <span>YOUR ACCOUNT</span>
            <strong>Citizen services</strong>
          </div>

          <nav className="citizen-navigation" aria-label="Citizen workspace">
            {navigation.map((item) => (
              <button
                key={item.id}
                type="button"
                className={
                  section === item.id
                    ? 'citizen-nav-item active'
                    : 'citizen-nav-item'
                }
                onClick={() => selectSection(item.id)}
                aria-current={section === item.id ? 'page' : undefined}
              >
                <span className="citizen-nav-number">{item.number}</span>
                <span>{item.label}</span>
                <span className="citizen-nav-arrow" aria-hidden="true">
                  →
                </span>
              </button>
            ))}
          </nav>

          <div className="citizen-sidebar-note">
            <span>IPOS SERVICE</span>
            <p>
              A secure platform for citizen reporting and access to police
              service information.
            </p>
          </div>
        </aside>

        <section className="citizen-main">
          <div className="citizen-page-heading">
            <div>
              <p className="citizen-eyebrow">LESOTHO MOUNTED POLICE SERVICE</p>
              <h1>
                {navigation.find((item) => item.id === section)?.label}
              </h1>
              <p className="citizen-page-description">
                {section === 'dashboard' &&
                  'Access your citizen services and reporting activity.'}
                {section === 'report' &&
                  'Provide details about an incident for police review.'}
                {section === 'reports' &&
                  'View the reports submitted through your citizen account.'}
                {section === 'alerts' &&
                  'Public announcements and safety information.'}
                {section === 'stations' &&
                  'Information about police stations and contact services.'}
              </p>
            </div>
            <span className="citizen-role-label">CITIZEN PORTAL</span>
          </div>

          {section === 'dashboard' && (
            <div className="citizen-dashboard">
              <section className="citizen-welcome-card">
                <div>
                  <span>WELCOME TO YOUR IPOS ACCOUNT</span>
                  <h2>Public service. Connected.</h2>
                  <p>
                    Use this workspace to submit incident reports and review
                    the reports associated with your account.
                  </p>
                  <button
                    className="citizen-primary-button"
                    type="button"
                    onClick={() => selectSection('report')}
                  >
                    Report an incident <span aria-hidden="true">→</span>
                  </button>
                </div>
                <div className="citizen-welcome-mark" aria-hidden="true">
                  IPOS
                </div>
              </section>

              <div className="citizen-summary-grid">
                <article className="citizen-summary-card">
                  <span>SUBMITTED REPORTS</span>
                  <strong>
                    {reportsLoading ? '—' : reports.length}
                  </strong>
                  <small>Reports linked to your account</small>
                </article>

                <article className="citizen-summary-card">
                  <span>ACCOUNT ROLE</span>
                  <strong>Citizen</strong>
                  <small>Authenticated IPOS account</small>
                </article>
              </div>

              {reportsError && (
                <p className="citizen-error" role="alert">
                  {reportsError}
                </p>
              )}

              <section className="citizen-dashboard-actions">
                <div>
                  <span className="citizen-section-kicker">YOUR SERVICES</span>
                  <h2>Quick access</h2>
                </div>
                <button
                  type="button"
                  onClick={() => selectSection('reports')}
                >
                  View my reports <span aria-hidden="true">→</span>
                </button>
              </section>
            </div>
          )}

          {section === 'report' && (
            <section className="citizen-panel">
              <div className="citizen-panel-heading">
                <span className="citizen-section-kicker">INCIDENT INTAKE</span>
                <h2>Submit an incident report</h2>
                <p>
                  Enter the information you know. The incident date and
                  location are optional if they are not known.
                </p>
              </div>

              {formError && (
                <p className="citizen-error" role="alert">
                  {formError}
                </p>
              )}

              {successMessage && (
                <p className="citizen-success" role="status">
                  {successMessage}
                </p>
              )}

              <form
                className="citizen-report-form"
                onSubmit={handleReportSubmit}
              >
                <label>
                  Report title <span>*</span>
                  <input
                    type="text"
                    value={reportTitle}
                    onChange={(event) => setReportTitle(event.target.value)}
                    maxLength={200}
                    placeholder="Briefly describe the incident"
                    required
                  />
                </label>

                <label>
                  Incident description <span>*</span>
                  <textarea
                    value={description}
                    onChange={(event) => setDescription(event.target.value)}
                    placeholder="Describe what happened, including relevant details."
                    rows={6}
                    required
                  />
                </label>

                <label>
                  Incident location
                  <input
                    type="text"
                    value={incidentLocation}
                    onChange={(event) =>
                      setIncidentLocation(event.target.value)
                    }
                    maxLength={255}
                    placeholder="Town, village, area or other known location"
                  />
                </label>

                <label>
                  Date and time of incident
                  <input
                    type="datetime-local"
                    value={incidentDateTime}
                    onChange={(event) =>
                      setIncidentDateTime(event.target.value)
                    }
                  />
                </label>

                <p className="citizen-form-note">
                  Required fields are marked with an asterisk. Only submit
                  information you believe to be accurate. Do not use this
                  online form for an emergency requiring immediate assistance.
                </p>

                <button
                  className="citizen-primary-button"
                  type="submit"
                  disabled={formSubmitting}
                >
                  {formSubmitting ? 'Submitting report…' : 'Submit report'}
                </button>
              </form>
            </section>
          )}

          {section === 'reports' && (
            <section className="citizen-panel">
              <div className="citizen-panel-heading citizen-reports-heading">
                <div>
                  <span className="citizen-section-kicker">REPORT HISTORY</span>
                  <h2>My submitted reports</h2>
                  <p>
                    Only reports submitted through your authenticated account
                    are displayed here.
                  </p>
                </div>
                <button
                  className="citizen-secondary-button"
                  type="button"
                  onClick={() => void loadReports()}
                  disabled={reportsLoading}
                >
                  {reportsLoading ? 'Refreshing…' : 'Refresh'}
                </button>
              </div>

              {reportsError && (
                <p className="citizen-error" role="alert">
                  {reportsError}
                </p>
              )}

              {successMessage && (
                <p className="citizen-success" role="status">
                  {successMessage}
                </p>
              )}

              {reportsLoading ? (
                <p className="citizen-empty-state">Loading your reports…</p>
              ) : reports.length === 0 ? (
                <div className="citizen-empty-state">
                  <strong>No reports found</strong>
                  <p>
                    You have no submitted reports available in this account.
                  </p>
                  <button
                    className="citizen-primary-button"
                    type="button"
                    onClick={() => selectSection('report')}
                  >
                    Submit your first report <span aria-hidden="true">→</span>
                  </button>
                </div>
              ) : (
                <div className="citizen-report-list">
                  {reports.map((report) => (
                    <article
                      className="citizen-report-card"
                      key={report.report_id}
                    >
                      <div className="citizen-report-card-top">
                        <span className="citizen-report-reference">
                          {report.report_reference}
                        </span>
                        <span className="citizen-status">
                          {formatStatus(report.status)}
                        </span>
                      </div>

                      <h3>{report.report_title}</h3>
                      <p>{report.description}</p>

                      <div className="citizen-report-metadata">
                        <span>
                          Submitted: {formatDate(report.created_at)}
                        </span>
                        {report.incident_location && (
                          <span>Location: {report.incident_location}</span>
                        )}
                      </div>

                      {report.rejection_reason && (
                        <p className="citizen-rejection-reason">
                          Review note: {report.rejection_reason}
                        </p>
                      )}
                    </article>
                  ))}
                </div>
              )}
            </section>
          )}

          {(section === 'alerts' || section === 'stations') && (
            <section className="citizen-panel citizen-coming-soon">
              <span className="citizen-section-kicker">SERVICE INFORMATION</span>
              <h2>
                {section === 'alerts' ? 'Public alerts' : 'Police stations'}
              </h2>
              <p>
                {section === 'alerts'
                  ? 'Public alert information is not yet connected to the citizen workspace.'
                  : 'Verified police station directory information is not yet connected to the citizen workspace.'}
              </p>
              <span className="citizen-development-label">
                NOT YET IMPLEMENTED
              </span>
            </section>
          )}

          <footer className="citizen-footer">
            © 2026 Integrated Police Operations System · Lesotho Mounted
            Police Service
          </footer>
        </section>
      </div>
    </main>
  )
}

export default CitizenWorkspace
