import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, Cell } from 'recharts'
import { getRecords, getDashboardStats } from '../api/ingestion'
import DataTable from '../components/DataTable'
import { fmtCO2e } from '../utils/formatters'

const SCOPE_COLORS = { 1: '#ef4444', 2: '#f59e0b', 3: '#3b82f6' }

const STAT_CARDS = (s) => [
  { label: 'Total Records', value: s.total, color: 'var(--gray-700)', icon: '📋' },
  { label: 'Pending Review', value: s.pending, color: 'var(--amber)', icon: '⏳' },
  { label: 'Flagged', value: s.flagged, color: 'var(--red)', icon: '⚠️' },
  { label: 'Approved', value: s.approved, color: 'var(--green)', icon: '✅' },
  { label: 'Rejected', value: s.rejected, color: 'var(--gray-500)', icon: '✗' },
  { label: 'Approved CO₂e', value: fmtCO2e(s.total_co2e), color: 'var(--blue)', icon: '🌍' },
]

export default function Dashboard() {
  const [stats, setStats] = useState(null)
  const [records, setRecords] = useState([])
  const [filters, setFilters] = useState({ status: '', scope: '', source_type: '' })
  const nav = useNavigate()

  useEffect(() => { getDashboardStats().then(r => setStats(r.data)) }, [])

  useEffect(() => {
    const params = Object.fromEntries(Object.entries(filters).filter(([, v]) => v))
    getRecords(params).then(r => setRecords(r.data))
  }, [filters])

  const setFilter = (k, v) => setFilters(p => ({ ...p, [k]: v }))

  return (
    <div className="page">
      <div style={{ marginBottom: 28 }}>
        <div className="page-title">Review Dashboard</div>
        <div className="page-subtitle">Review, approve, and sign off emissions records before audit</div>
      </div>

      {/* Stat Cards */}
      {stats && (
        <div style={{ display: 'flex', gap: 14, flexWrap: 'wrap', marginBottom: 28 }}>
          {STAT_CARDS(stats.summary).map(s => (
            <div key={s.label} className="stat-card" style={{ flex: '1 1 140px' }}>
              <div style={{ fontSize: 20, marginBottom: 6 }}>{s.icon}</div>
              <div className="stat-label">{s.label}</div>
              <div className="stat-value" style={{ color: s.color }}>{s.value ?? 0}</div>
            </div>
          ))}
        </div>
      )}

      {/* Chart */}
      {stats && stats.by_scope.length > 0 && (
        <div className="card" style={{ padding: 24, marginBottom: 28 }}>
          <div style={{ fontSize: 13, fontWeight: 700, color: 'var(--gray-700)', textTransform: 'uppercase', letterSpacing: 0.5, marginBottom: 16 }}>
            Approved CO₂e by Scope
          </div>
          <ResponsiveContainer width="100%" height={180}>
            <BarChart
              data={stats.by_scope.map(d => ({ name: `Scope ${d.scope}`, co2e: parseFloat(d.co2e || 0) }))}
              margin={{ top: 4, right: 16, left: 0, bottom: 0 }}
            >
              <XAxis dataKey="name" tick={{ fontSize: 12, fill: 'var(--gray-500)' }} axisLine={false} tickLine={false} />
              <YAxis tick={{ fontSize: 11, fill: 'var(--gray-400)' }} axisLine={false} tickLine={false} tickFormatter={v => fmtCO2e(v)} width={80} />
              <Tooltip
                formatter={v => [fmtCO2e(v), 'CO₂e']}
                contentStyle={{ borderRadius: 8, border: '1px solid var(--gray-200)', fontSize: 12 }}
              />
              <Bar dataKey="co2e" radius={[6, 6, 0, 0]} maxBarSize={80}>
                {stats.by_scope.map(d => (
                  <Cell key={d.scope} fill={SCOPE_COLORS[d.scope] || '#9ca3af'} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
      )}

      {/* Filters + Table */}
      <div className="card" style={{ overflow: 'hidden' }}>
        <div style={{ padding: '16px 20px', borderBottom: '1px solid var(--gray-100)', display: 'flex', alignItems: 'center', gap: 10, flexWrap: 'wrap' }}>
          <span style={{ fontSize: 13, fontWeight: 700, color: 'var(--gray-700)', marginRight: 4 }}>Filter:</span>
          {[
            { key: 'status', opts: ['', 'pending', 'flagged', 'approved', 'rejected'], placeholder: 'All Statuses' },
            { key: 'scope', opts: ['', '1', '2', '3'], placeholder: 'All Scopes' },
            { key: 'source_type', opts: ['', 'sap', 'utility', 'travel'], placeholder: 'All Sources' },
          ].map(f => (
            <select
              key={f.key}
              className="select"
              value={filters[f.key]}
              onChange={e => setFilter(f.key, e.target.value)}
            >
              <option value="">{f.placeholder}</option>
              {f.opts.filter(Boolean).map(o => (
                <option key={o} value={o}>
                  {f.key === 'scope' ? `Scope ${o}` : o.charAt(0).toUpperCase() + o.slice(1)}
                </option>
              ))}
            </select>
          ))}
          <span style={{ marginLeft: 'auto', fontSize: 12, color: 'var(--gray-400)' }}>
            {records.length} record{records.length !== 1 ? 's' : ''}
          </span>
        </div>
        <DataTable records={records} onSelect={r => nav(`/records/${r.id}`)} />
      </div>
    </div>
  )
}
