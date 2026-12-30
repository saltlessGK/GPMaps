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
      {!isPending && !user && <Link to="/login">Log in</Link>}
      {user && (
        <>
          <span>
            {user.display_name}
            {user.role === 'moderator' && ' (moderator)'}
          </span>
          <button type="button" onClick={() => logout.mutate()} disabled={logout.isPending}>
            Log out
          </button>
        </>
      )}
    </nav>
  )
}