import { useEffect, useState } from 'react'
import { Navigate, useLocation } from 'react-router-dom'
import { apiRequest, clearToken, getToken } from '../services/api.js'

export default function ProtectedRoute({ children, roles }) {
  const [state, setState] = useState(() => ({ loading: Boolean(getToken()), user: null }))
  const location = useLocation()
  const token = getToken()

  useEffect(() => {
    let active = true
    if (!token) return () => { active = false }
    apiRequest('/auth/me')
      .then((user) => { if (active) setState({ loading: false, user }) })
      .catch(() => { clearToken(); if (active) setState({ loading: false, user: null }) })
    return () => { active = false }
  }, [token])

  if (state.loading) return <main className="route-loading" role="status">Checking your learning space…</main>
  if (!state.user) return <Navigate to="/login" replace state={{ from: location.pathname }} />
  if (roles && !roles.includes(state.user.role)) return <Navigate to="/app" replace />
  return children
}
