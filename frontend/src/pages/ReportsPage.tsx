import { useState } from 'react'
import { Link } from 'react-router-dom'
import ReportCard from '../components/ReportCard'
import { useUser } from '../hooks/useAuth'
import {
  useConflicts,
  useMyReports,
  usePlaces,
  usePublicReports,
  useSubmitReport,
} from '../hooks/useReports'

const EMPTY = { conflict_id: '', place_id: '', observed_on: '', title: '', body: '' }

function ReportForm() {
  const [form, setForm] = useState(EMPTY)
  const { data: conflicts = [] } = useConflicts()
  const { data: places = [] } = usePlaces(form.conflict_id)
  const submit = useSubmitReport()
  const today = new Date().toLocaleDateString('en-CA') // written as 2026-12-30

  return (
    <form
      className="stack"
      onSubmit={(event) => {
        event.preventDefault()
        submit.mutate(form, { onSuccess: () => setForm(EMPTY) })
      }}
    >
      <label>
        Conflict
        <select
          value={form.conflict_id}
          // The cities depend on the conflict, so changing it clears the city.
          onChange={(event) => setForm({ ...form, conflict_id: event.target.value, place_id: '' })}
          required
        >
          <option value="">Choose a conflict</option>
          {conflicts.map((conflict) => (
            <option key={conflict.id} value={conflict.id}>
              {conflict.name}
            </option>
          ))}
        </select>
      </label>
      <label>
        City
        <select
          value={form.place_id}
          onChange={(event) => setForm({ ...form, place_id: event.target.value })}
          disabled={!form.conflict_id}
          required
        >
          <option value="">Choose the nearest city</option>
          {places.map((place) => (
            <option key={place.id} value={place.id}>
              {place.name}
            </option>
          ))}
        </select>
      </label>
      <label>
        Date you saw it
        <input
          type="date"
          value={form.observed_on}
          max={today}
          onChange={(event) => setForm({ ...form, observed_on: event.target.value })}
          required
        />
      </label>
      <label>
        Title
        <input
          value={form.title}
          onChange={(event) => setForm({ ...form, title: event.target.value })}
          minLength={5}
          maxLength={100}
          required
        />
      </label>
      <label>
        What happened
        <textarea
          rows={5}
          value={form.body}
          onChange={(event) => setForm({ ...form, body: event.target.value })}
          minLength={10}
          maxLength={2000}
          required
        />
      </label>
      <p className="quiet">
        Everyone can read your report, but only moderators see your name. Leave out names, addresses
        and phone numbers.
      </p>
      {submit.error && (
        <p className="error" role="alert">
          {submit.error.message}
        </p>
      )}
      {submit.isSuccess && (
        <p role="status">Report sent. It stays unverified until a moderator checks it.</p>
      )}
      <button type="submit" disabled={submit.isPending}>
        Send report
      </button>
    </form>
  )
}

function MyReports() {
  const { data: reports = [] } = useMyReports()
  if (reports.length === 0) return null
  return (
    <section>
      <h2>Your reports</h2>
      <ul className="reports">
        {reports.map((report) => (
          <ReportCard key={report.id} report={report} history={report.history} />
        ))}
      </ul>
    </section>
  )
}

export default function ReportsPage() {
  const { data: user } = useUser()
  const { data: reports, error } = usePublicReports()

  return (
    <main className="page">
      <h1>Community reports</h1>
      <div className="columns">
        <section>
          <h2>Send a report</h2>
          {user ? (
            <ReportForm />
          ) : (
            <p>
              <Link to="/login">Log in</Link> to send a report.
            </p>
          )}
        </section>
        <div>
          {user && <MyReports />}
          <section>
            <h2>Everyone's reports</h2>
            <p className="quiet">
              Reports are written by users. Unverified means no moderator has confirmed it yet.
            </p>
            {error && <p className="error">{error.message}</p>}
            {reports?.length === 0 && <p>No reports yet.</p>}
            <ul className="reports">
              {reports?.map((report) => <ReportCard key={report.id} report={report} />)}
            </ul>
          </section>
        </div>
      </div>
    </main>
  )
}