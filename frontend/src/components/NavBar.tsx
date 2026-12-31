import { Link } from 'react-router-dom'
import { useLogout, useUser } from '../hooks/useAuth'

export default function NavBar() {
  const { data: user, isPending } = useUser()
  const logout = useLogout()

  return (
    <nav className="navbar">
      <Link to="/" className="navbar-brand">
        GPMaps
      </Link>
      <Link to="/reports">Reports</Link>
      {user?.role === 'moderator' && <Link to="/moderation">Review</Link>}
      {!isPending && !user && <Link to="/login">Log in</Link>}
      {user && (
        <>
          <span>{user.display_name}</span>
          <button type="button" onClick={() => logout.mutate()} disabled={logout.isPending}>
            Log out
          </button>
        </>
      )}
    </nav>
  )
}