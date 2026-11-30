import { BookOpen, BrainCircuit, ChartNoAxesCombined, House, Languages, LogIn, Menu, Shield, Sparkles, X } from 'lucide-react'
import { useEffect, useState } from 'react'
import { NavLink, Outlet, Link, useNavigate } from 'react-router-dom'
import { apiRequest, clearToken, getToken } from '../services/api.js'

const navItems = [
  { to: '/app', label: 'My learning', icon: House },
  { to: '/tutor', label: 'AI tutor', icon: Sparkles },
  { to: '/translate', label: 'Translation', icon: Languages },
  { to: '/learn', label: 'Learning centre', icon: BookOpen },
  { to: '/quiz', label: 'Practice quiz', icon: BrainCircuit },
]

function useApiStatus() {
  const [status, setStatus] = useState('checking')
  useEffect(() => {
    fetch('/api/v1/health')
      .then((response) => response.ok ? response.json() : Promise.reject())
      .then(() => setStatus('connected'))
      .catch(() => setStatus('offline'))
  }, [])
  return status
}

export default function AppLayout() {
  const [menuOpen, setMenuOpen] = useState(false)
  const [user, setUser] = useState(null)
  const apiStatus = useApiStatus()
  const navigate = useNavigate()

  useEffect(() => {
    if (getToken()) apiRequest('/auth/me').then(setUser).catch(() => { clearToken(); setUser(null) })
  }, [])

  function signOut() {
    clearToken()
    setUser(null)
    navigate('/')
  }

  return (
    <div className="app-shell">
      <header className="app-topbar">
        <Link className="brand" to="/" aria-label="Vernacular AI home">
          <span className="brand-mark">v.</span><span>vernacular<span className="brand-light"> ai</span></span>
        </Link>
        <div className="topbar-right">
          <span className={`api-indicator api-indicator--${apiStatus}`}>
            <span /> API {apiStatus === 'connected' ? 'connected' : apiStatus === 'checking' ? 'checking' : 'offline'}
          </span>
          {user ? <><span className="topbar-user">{user.name}</span><button className="topbar-login topbar-signout" onClick={signOut} type="button">Sign out</button></> : <Link className="topbar-login" to="/login"><LogIn size={16} /> Sign in</Link>}
          <button className="icon-button menu-toggle" aria-label={menuOpen ? 'Close navigation' : 'Open navigation'} aria-expanded={menuOpen} onClick={() => setMenuOpen(!menuOpen)}>
            {menuOpen ? <X size={21} /> : <Menu size={21} />}
          </button>
        </div>
      </header>
      <div className="app-body">
        <aside className={`sidebar ${menuOpen ? 'sidebar--open' : ''}`}>
          <p className="sidebar-label">LEARN</p>
          <nav aria-label="Learning navigation" className="side-nav">
            {navItems.map(({ to, label, icon: Icon }) => (
              <NavLink key={to} to={to} onClick={() => setMenuOpen(false)} className={({ isActive }) => `side-link${isActive ? ' side-link--active' : ''}`}>
                <Icon size={18} strokeWidth={1.8} /><span>{label}</span>
              </NavLink>
            ))}
          </nav>
          <p className="sidebar-label sidebar-label--spaced">FOR EDUCATORS</p>
          <nav aria-label="Educator navigation" className="side-nav">
            <NavLink to="/teacher" onClick={() => setMenuOpen(false)} className={({ isActive }) => `side-link${isActive ? ' side-link--active' : ''}`}><ChartNoAxesCombined size={18} /><span>Teacher space</span></NavLink>
            <NavLink to="/admin" onClick={() => setMenuOpen(false)} className={({ isActive }) => `side-link${isActive ? ' side-link--active' : ''}`}><Shield size={18} /><span>Admin space</span></NavLink>
          </nav>
          <div className="sidebar-footer">
            <div className="language-mini"><span className="language-mini__globe">Aa</span><span><strong>Learning in</strong><br />English · తెలుగు</span></div>
            <p>More languages will be added after evaluation.</p>
          </div>
        </aside>
        <main className="main-content"><Outlet /></main>
      </div>
    </div>
  )
}
