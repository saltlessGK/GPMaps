import { useState } from 'react'
import ReportCard from '../components/ReportCard'
import { useUser } from '../hooks/useAuth'
import {
  useConflictEvents,
  useDecide,
  useReviewQueue,
  type QueueReport,
  type Status,
} from '../hooks/useReports'

const TABS: { status: Status; name: string }[] = [
  { status: 'submitted', name: 'New' },
  { status: 'under_review', name: 'Under review' },
  { status: 'verified', name: 'Verified' },
  { status: 'rejected', name: 'Rejected' },
]

type DecisionProps = { report: QueueReport; onMoved: (status: Status) => void }

// The reason and the buttons under a report that still needs a decision.
function DecisionForm({ report, onMoved }: DecisionProps) {
  const [reason, setReason] = useState('')
  const [eventId, setEventId] = useState('')
  const { data: events = [] } = useConflictEvents(report.conflict_id)
  const decide = useDecide()
  const ready = reason.trim().length >= 5 && !decide.isPending

    const move = async (status: Status) => {
    try {
      await decide.mutateAsync({
        id: report.id,
        expected_status: report.status, // refused if another moderator was faster
        status,
        reason,
        event_id: status === 'verified' && eventId ? eventId : undefined,
      })
      onMoved(status) // open the tab the report is in now
    } catch {
      // The message is shown under the form through decide.error.
    }
  }

  return (
    <div className="stack decision">
      <label>
        Reason (at least 5 characters, the reporter can read it)
        <textarea rows={2} value={reason} onChange={(event) => setReason(event.target.value)} />
      </label>
      {report.status === 'under_review' && (
        <label>
          Matches this event (optional, only when you verify)
          <select value={eventId} onChange={(event) => setEventId(event.target.value)}>
            <option value="">No matching event</option>
            {events.map((event) => (
              <option key={event.id} value={event.id}>
                {event.date} {event.region}
              </option>
            ))}
          </select>
        </label>
      )}
      {decide.error && (
        <p className="error" role="alert">
          {decide.error.message}
        </p>
      )}
      <div className="buttons">
        {report.status === 'submitted' ? (
          <button type="button" disabled={!ready} onClick={() => move('under_review')}>
            Start review
          </button>
        ) : (
          <>
            <button type="button" disabled={!ready} onClick={() => move('verified')}>
              Verify
            </button>
            <button
              type="button"
              className="secondary"
              disabled={!ready}
              onClick={() => move('rejected')}
            >
              Reject
            </button>
          </>
        )}
      </div>
    </div>
  )
}

function ReviewQueue() {
  const [status, setStatus] = useState<Status>('submitted')
  const { data: reports, error } = useReviewQueue(status)
  const open = status === 'submitted' || status === 'under_review'

  return (
    <>
      <div className="tabs">
        {TABS.map((tab) => (
          <button
            key={tab.status}
            type="button"
            aria-pressed={tab.status === status}
            onClick={() => setStatus(tab.status)}
          >
            {tab.name}
          </button>
        ))}
      </div>
      {error && <p className="error">{error.message}</p>}
      {reports?.length === 0 && <p>No reports here.</p>}
      <ul className="reports">
        {reports?.map((report) => (
          <ReportCard key={report.id} report={report} history={report.history}>
            <p className="quiet">Sent by {report.reporter}</p>
            {open && <DecisionForm report={report} onMoved={setStatus} />}
          </ReportCard>
        ))}
      </ul>
    </>
  )
}

// Hiding this page is only for convenience: the API itself refuses everyone else.
export default function ModerationPage() {
  const { data: user, isPending } = useUser()
  return (
    <main className="page page-narrow">
      <h1>Review reports</h1>
      {user?.role === 'moderator' ? (
        <ReviewQueue />
      ) : (
        !isPending && <p>Only moderators can review reports.</p>
      )}
    </main>
  )
}