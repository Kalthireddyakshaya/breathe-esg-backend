import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { login } from '../api/emissions'

export default function Login({ onLogin }) {
  const [creds, setCreds] = useState({ username: '', password: '' })
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const nav = useNavigate()

  const submit = async e => {
    e.preventDefault()
    setLoading(true)
    setError('')
    try {
      await login(creds.username, creds.password)
      onLogin()
      nav('/dashboard')
    } catch {
      setError('Invalid username or password')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div style={{
      minHeight: '100vh',
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'center',
      background: 'linear-gradient(135deg, #eff6ff 0%, #f0fdf4 100%)',
    }}>
      <div style={{ width: 400 }}>
        {/* Logo */}
        <div style={{ textAlign: 'center', marginBottom: 32 }}>
          <div style={{ fontSize: 40, marginBottom: 8 }}>🌿</div>
          <div style={{ fontSize: 26, fontWeight: 900, color: 'var(--blue)', letterSpacing: '-0.5px' }}>
            Breathe ESG
          </div>
          <div style={{ color: 'var(--gray-500)', fontSize: 14, marginTop: 4 }}>
            Emissions data ingestion & review
          </div>
        </div>

        {/* Card */}
        <div className="card" style={{ padding: 36 }}>
          <div style={{ fontSize: 16, fontWeight: 700, color: 'var(--gray-900)', marginBottom: 20 }}>
            Sign in to your account
          </div>

          <form onSubmit={submit}>
            <div style={{ marginBottom: 16 }}>
              <label style={{ display: 'block', fontSize: 12, fontWeight: 600, color: 'var(--gray-700)', marginBottom: 6 }}>
                Username
              </label>
              <input
                className="input"
                type="text"
                value={creds.username}
                onChange={e => setCreds(p => ({ ...p, username: e.target.value }))}
                placeholder="Enter your username"
                required
                autoFocus
              />
            </div>

            <div style={{ marginBottom: 20 }}>
              <label style={{ display: 'block', fontSize: 12, fontWeight: 600, color: 'var(--gray-700)', marginBottom: 6 }}>
                Password
              </label>
              <input
                className="input"
                type="password"
                value={creds.password}
                onChange={e => setCreds(p => ({ ...p, password: e.target.value }))}
                placeholder="Enter your password"
                required
              />
            </div>

            {error && (
              <div className="alert alert-red" style={{ marginBottom: 16 }}>
                {error}
              </div>
            )}

            <button
              type="submit"
              className="btn btn-primary"
              disabled={loading}
              style={{ width: '100%', justifyContent: 'center', padding: '10px 0', fontSize: 14 }}
            >
              {loading ? 'Signing in…' : 'Sign in →'}
            </button>
          </form>

          <div style={{
            marginTop: 20,
            padding: '12px 16px',
            background: 'var(--gray-50)',
            borderRadius: 6,
            border: '1px solid var(--gray-200)',
          }}>
            <div style={{ fontSize: 11, fontWeight: 700, color: 'var(--gray-500)', textTransform: 'uppercase', letterSpacing: 0.5, marginBottom: 6 }}>
              Demo credentials
            </div>
            {[['analyst', 'demo1234', 'Analyst'], ['admin', 'admin1234', 'Admin']].map(([u, p, r]) => (
              <div key={u} style={{ display: 'flex', justifyContent: 'space-between', fontSize: 12, color: 'var(--gray-700)', marginBottom: 2 }}>
                <span><strong>{u}</strong> / {p}</span>
                <span style={{ color: 'var(--gray-400)' }}>{r}</span>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  )
}
