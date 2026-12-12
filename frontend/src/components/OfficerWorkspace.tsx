import { useCallback, useEffect, useState } from 'react'
import { useAuth } from '../useAuth'
import './OfficerWorkspace.css'

interface OperationalReport {
  report_id: number
  report_reference: string
  source_type: string
  submitted_by_account_id: number
  report_title: string
  description: string
  incident_datetime: string | null
  incident_location: string | null
  station_id: number | null
  status: string
  rejection_reason: string | null
  created_at: string
  updated_at: string
}

function formatDate(value: string | null) {
  if (!value) return 'Not provided'

  const date = new Date(value)

  if (Number.isNaN(date.getTime())) return 'Date unavailable'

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

function OfficerWorkspace() {
  const { user, accessToken, logout } = useAuth()

  const [reports, setReports] = useState<OperationalReport[]>([])
  const [selectedReport, setSelectedReport] =
    useState<OperationalReport | null>(null)

  const [reportsLoading, setReportsLoading] = useState(false)
  const [detailLoading, setDetailLoading] = useState(false)
  const [reportsError, setReportsError] = useState('')
  const [detailError, setDetailError] = useState('')

  const loadReports = useCallback(async () => {
    if (!accessToken) return

    setReportsLoading(true)
    setReportsError('')

    try {
      const response = await fetch('/api/reports', {
        headers: {
          Authorization: `Bearer ${accessToken}`,
        },
      })

      if (response.status === 401) {
        logout()
        return
      }

      if (!response.ok) {
        setReportsError(
          'Your assigned reports could not be loaded. Please try again.',
        )
        return
      }

      const data: unknown = await response.json()

      if (!Array.isArray(data)) {
        setReportsError('The server returned an unexpected reports response.')
        return
      }

      const reportList = data as OperationalReport[]
      setReports(reportList)

      setSelectedReport((current) => {
        if (!current) return null

        return reportList.find(
          (report) => report.report_id === current.report_id,
        ) ?? null
      })
    } catch {
      setReportsError(
        'Unable to connect to IPOS. Check that the backend is running.',
      )
    } finally {
      setReportsLoading(false)
    }
  }, [accessToken, logout])

  const loadReportDetails = useCallback(
    async (reportId: number) => {
      if (!accessToken) return

      setDetailLoading(true)
      setDetailError('')
      setSelectedReport(null)

      try {
        const response = await fetch(`/api/reports/${reportId}`, {
          headers: {
            Authorization: `Bearer ${accessToken}`,
          },
        })

        if (response.status === 401) {
          logout()
          return
        }

        if (!response.ok) {
          setDetailError(
            response.status === 404
              ? 'This report is no longer available to your account.'
              : 'Report details could not be loaded. Please try again.',
          )
          return
        }

        const data: OperationalReport = await response.json()
        setSelectedReport(data)
      } catch {
        setDetailError('Unable to connect to IPOS. Please try again.')
      } finally {
        setDetailLoading(false)
      }
    },
    [accessToken, logout],
  )

  useEffect(() => {
    void loadReports()
  }, [loadReports])

  const pendingReports = reports.filter(
    (report) => report.status === 'PENDING_TRIAGE',
  ).length

  const otherReports = reports.length - pendingReports

  return (
    <main className="officer-workspace">
      <header className="officer-header">
        <a className="officer-brand" href="/" aria-label="IPOS home">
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
          className="officer-logout"
          type="button"
          onClick={logout}
        >
          Sign out
        </button>
      </header>

      <section className="officer-content">
        <div className="officer-welcome">
          <div>
            <p className="officer-eyebrow">POLICE OPERATIONS</p>
            <h1>Officer Workspace</h1>
            <p>
              Welcome, {user?.email}. Manage and review reports assigned
              to your account.
            </p>
          </div>

          <button
            className="officer-refresh"
            type="button"
            onClick={() => void loadReports()}
            disabled={reportsLoading}
          >
            {reportsLoading ? 'Refreshing...' : 'Refresh reports'}
          </button>
        </div>

        <section className="officer-summary" aria-label="Report summary">
          <article className="officer-summary-card">
            <span>Total accessible reports</span>
            <strong>{reports.length}</strong>
          </article>

          <article className="officer-summary-card">
            <span>Pending triage</span>
            <strong>{pendingReports}</strong>
          </article>

          <article className="officer-summary-card">
            <span>Other statuses</span>
            <strong>{otherReports}</strong>
          </article>
        </section>

        <div className="officer-main-grid">
          <section className="officer-reports-panel">
            <div className="officer-panel-heading">
              <div>
                <p className="officer-eyebrow">YOUR ASSIGNMENTS</p>
                <h2>Accessible reports</h2>
              </div>
              <span>{reports.length} reports</span>
            </div>

            {reportsError && (
              <p className="officer-error" role="alert">
                {reportsError}
              </p>
            )}

            {reportsLoading && reports.length === 0 && (
              <p className="officer-message">
                Loading assigned reports...
              </p>
            )}

            {!reportsLoading &&
              !reportsError &&
              reports.length === 0 && (
                <div className="officer-empty">
                  <h3>No accessible reports</h3>
                  <p>
                    Reports will appear here when a supervisor grants
                    your account access.
                  </p>
                </div>
              )}

            <div className="officer-report-list">
              {reports.map((report) => (
                <button
                  type="button"
                  key={report.report_id}
                  className={`officer-report-item ${
                    selectedReport?.report_id === report.report_id
                      ? 'selected'
                      : ''
                  }`}
                  onClick={() =>
                    void loadReportDetails(report.report_id)
                  }
                >
                  <span className="officer-report-reference">
                    {report.report_reference}
                  </span>

                  <strong>{report.report_title}</strong>

                  <span className="officer-report-meta">
                    {formatStatus(report.status)} ·{' '}
                    {formatDate(report.created_at)}
                  </span>
                </button>
              ))}
            </div>
          </section>

          <section className="officer-details-panel">
            <p className="officer-eyebrow">REPORT INFORMATION</p>
            <h2>Report details</h2>

            {detailLoading && (
              <p className="officer-message">
                Loading report details...
              </p>
            )}

            {detailError && (
              <p className="officer-error" role="alert">
                {detailError}
              </p>
            )}

            {!selectedReport && !detailLoading && !detailError && (
              <p className="officer-message">
                Select a report to view its full details.
              </p>
            )}

            {selectedReport && (
              <div className="officer-detail-content">
                <span className="officer-report-reference">
                  {selectedReport.report_reference}
                </span>

                <h3>{selectedReport.report_title}</h3>

                <span className="officer-status">
                  {formatStatus(selectedReport.status)}
                </span>

                <dl>
                  <div>
                    <dt>Description</dt>
                    <dd>{selectedReport.description}</dd>
                  </div>

                  <div>
                    <dt>Incident location</dt>
                    <dd>
                      {selectedReport.incident_location || 'Not provided'}
                    </dd>
                  </div>

                  <div>
                    <dt>Incident date and time</dt>
                    <dd>{formatDate(selectedReport.incident_datetime)}</dd>
                  </div>

                  <div>
                    <dt>Station ID</dt>
                    <dd>{selectedReport.station_id ?? 'Not assigned'}</dd>
                  </div>

                  <div>
                    <dt>Report source</dt>
                    <dd>{formatStatus(selectedReport.source_type)}</dd>
                  </div>

                  <div>
                    <dt>Submitted by account</dt>
                    <dd>{selectedReport.submitted_by_account_id}</dd>
                  </div>

                  <div>
                    <dt>Submitted</dt>
                    <dd>{formatDate(selectedReport.created_at)}</dd>
                  </div>

                  <div>
                    <dt>Last updated</dt>
                    <dd>{formatDate(selectedReport.updated_at)}</dd>
                  </div>

                  {selectedReport.rejection_reason && (
                    <div>
                      <dt>Rejection reason</dt>
                      <dd>{selectedReport.rejection_reason}</dd>
                    </div>
                  )}
                </dl>
              </div>
            )}
          </section>
        </div>

        <p className="officer-security-notice">
          Access is restricted to reports assigned to your account.
          All report access is verified by the IPOS backend.
        </p>
      </section>

      <footer className="officer-footer">
        © 2026 Integrated Police Operations System ·
        Lesotho Mounted Police Service
      </footer>
    </main>
  )
}

export default OfficerWorkspace
