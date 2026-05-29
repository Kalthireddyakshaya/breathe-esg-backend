import { useState, useEffect } from 'react'
import { BrowserRouter, Routes, Route, Navigate, NavLink, useNavigate } from 'react-router-dom'
import Login from './pages/Login'
import Dashboard from './pages/Dashboard'
import Upload from './pages/Upload'
import RecordDetail from './pages/RecordDetail'
import { getMe, logout } from './api/emissions'

function Nav({ user, onLogout }) {
  const nav = useNavigate()
  return (
    <nav className="nav">
      <div className="nav-brand">
        🌿 Breathe ESG
      </div>
      <NavLink to="/dashboard" className={({ isActive }) => 'nav-link' + (isActive ? ' active' : '')}>
        Dashboard
      </NavLink>
      <NavLink to="/upload" className={({ isActive }) => 'nav-link' + (isActive ? ' active' : '')}>
        Upload
      </NavLink>
      <div style={{ marginLeft: 'auto', display: 'flex', alignItems: 'center', gap: 12 }}>
        {user && (
          <div style={{ textAlign: 'right' }}>
            <div style={{ fontSize: 13, fontWeight: 600, color: 'var(--gray-700)' }}>{user.username}</div>
            <div style={{ fontSize: 11, color: 'var(--gray-400)' }}>{user.organisation?.name}</div>
          </div>
        )}
        <button
          className="btn btn-ghost"
          onClick={() => { logout(); onLogout(); nav('/login') }}
          style={{ fontSize: 12, padding: '5px 12px' }}
        >
          Sign out
        </button>
      </div>
    </nav>
  )
}

function ProtectedLayout({ user, onLogout, children }) {
  if (!localStorage.getItem('access_token')) return <Navigate to="/login" replace />
  return (
    <div style={{ minHeight: '100vh', background: 'var(--gray-50)' }}>
      <Nav user={user} onLogout={onLogout} />
      <div className="page-content">
        {children}
      </div>
    </div>
  )
}

export default function App() {
  const [user, setUser] = useState(null)
  const [checked, setChecked] = useState(false)

  useEffect(() => {
    if (localStorage.getItem('access_token')) {
      getMe()
        .then(r => setUser(r.data))
        .catch(() => {
          // Token expire aithe clear cheyaliki
          localStorage.removeItem('access_token')
          localStorage.removeItem('refresh_token')
        })
        .finally(() => setChecked(true))
    } else {
      setChecked(true)
    }
  }, [])

  const handleLogin = () => {
    getMe().then(r => setUser(r.data)).catch(() => {})
  }

  if (!checked) return null

  return (
    <BrowserRouter>
      <Routes>
        <Route path="/login" element={<Login onLogin={handleLogin} />} />
        <Route path="/dashboard" element={
          <ProtectedLayout user={user} onLogout={() => setUser(null)}>
            <Dashboard />
          </ProtectedLayout>
        } />
        <Route path="/upload" element={
          <ProtectedLayout user={user} onLogout={() => setUser(null)}>
            <Upload />
          </ProtectedLayout>
        } />
        <Route path="/records/:id" element={
          <ProtectedLayout user={user} onLogout={() => setUser(null)}>
            <RecordDetail />
          </ProtectedLayout>
        } />
        <Route path="*" element={<Navigate to="/dashboard" replace />} />
      </Routes>
    </BrowserRouter>
  )
}