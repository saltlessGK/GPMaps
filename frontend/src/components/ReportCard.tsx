import type { ReactNode } from 'react'
import type { Change, Report } from '../hooks/useReports'

const longDate = (day: string) =>
  new Date(`${day}T00:00`).toLocaleDateString('en-GB', {
    day: 'numeric',
    month: 'long',
    year: 'numeric',
  })

type Props = { report: Report; history?: Change[]; children?: ReactNode }

// One report. The label (Unverified, Verified...) is always shown next to the title.
export default function ReportCard({ report, history = [], children }: Props) {
  return (
    <li className="report">
      <div className="report-head">
        <h3>{report.title}</h3>
        <span className={report.label === 'Verified' ? 'tag tag-verified' : 'tag'}>
          {report.label}
        </span>
      </div>
      <p className="quiet">
        {report.place}, seen on {longDate(report.observed_on)}
      </p>
      <p>{report.body}</p>
      {history.length > 0 && (
        <ul className="history">
          {history.map((change) => (
            <li key={change.changed_at}>
              {change.to_status === 'under_review' ? 'Review started' : null}
              {change.to_status === 'verified' ? 'Verified' : null}
              {change.to_status === 'rejected' ? 'Rejected' : null}
              {change.moderator && ` by ${change.moderator}`}: {change.reason}
            </li>
          ))}
        </ul>
      )}
      {children}
    </li>
  )
}