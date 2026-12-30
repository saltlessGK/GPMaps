import { useState } from 'react'
import { Link, Navigate } from 'react-router-dom'
import Globe from '../components/Globe'
import { useLogin, useUser } from '../hooks/useAuth'

// The same form is used for both pages; registering also asks for a display name.
export default function LoginPage({ register = false }: { register?: boolean }) {
  const { data: user } = useUser()
  const login = useLogin()
  const [name, setName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')

  if (user) return <Navigate to="/" replace />

  const title = register ? 'Create an account' : 'Log in'

  return (
    <main className="auth-page">
         <Globe />
      <form
        className="auth-form"
        onSubmit={(event) => {
          event.preventDefault()
          login.mutate({ email, password, display_name: register ? name.trim() : undefined })
        }}
      >
        <h1>{title}</h1>
                <p>
          {register
            ? 'Readers never see your name or exact location on a report.'
            : 'Send reports from the ground and follow their review.'}
        </p>

        {register && (
          <label>
            Display name
            <input
              value={name}
              onChange={(event) => setName(event.target.value)}
              autoComplete="nickname"
              pattern=".*\S.*"
              title="Enter a name"
              maxLength={50}
              required
            />
          </label>
        )}
        <label>
          Email
          <input
            type="email"
            value={email}
            onChange={(event) => setEmail(event.target.value)}
            autoComplete="email"
            required
          />
        </label>
        <label>
          Password
          <input
            type="password"
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            autoComplete={register ? 'new-password' : 'current-password'}
            minLength={register ? 8 : undefined}
            aria-describedby={register ? 'password-help' : undefined}
            required
          />
          {register && <small id="password-help">At least 8 characters</small>}
        </label>

        {login.error && (
          <p className="auth-error" role="alert">
            {login.error.message}
          </p>
        )}
        <button type="submit" disabled={login.isPending}>
          {login.isPending ? 'Please wait' : title}
        </button>

        {register ? (
          <p>
            Already have an account? <Link to="/login">Log in</Link>
          </p>
        ) : (
          <p>
            New to GPMaps? <Link to="/register">Create an account</Link>
          </p>
        )}
      </form>
    </main>
  )
}