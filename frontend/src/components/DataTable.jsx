import StatusBadge from './StatusBadge'
import { fmtCO2e, fmtDate, fmtNum, scopeLabel, sourceLabel } from '../utils/formatters'

const SOURCE_COLORS = {
  sap:     { bg: '#eff6ff', color: '#1d4ed8' },
  utility: { bg: '#f0fdf4', color: '#065f46' },
  travel:  { bg: '#fdf4ff', color: '#7c3aed' },
}

const SCOPE_COLORS = {
  1: { bg: '#fef2f2', color: '#dc2626' },
  2: { bg: '#fffbeb', color: '#d97706' },
  3: { bg: '#eff6ff', color: '#2563eb' },
}

export default function DataTable({ records, onSelect }) {
  if (!records.length) return (
    <div style={{ padding: 48, textAlign: 'center', color: 'var(--gray-400)' }}>
      <div style={{ fontSize: 32, marginBottom: 8 }}>🔍</div>
      <div style={{ fontSize: 14 }}>No records match the current filters.</div>
    </div>
  )

  return (
    <div style={{ overflowX: 'auto' }}>
      <table className="data-table">
        <thead>
          <tr>
            {['Date', 'Source', 'Scope', 'Category', 'Activity', 'CO₂e', 'Facility', 'Status', ''].map(h => (
              <th key={h}>{h}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {records.map(r => {
            const sc = SOURCE_COLORS[r.source_type] || {}
            const scp = SCOPE_COLORS[r.scope] || {}
            return (
              <tr
                key={r.id}
                onClick={() => onSelect(r)}
                className={r.is_anomaly ? 'anomaly' : ''}
              >
                <td style={{ color: 'var(--gray-500)', fontSize: 12, whiteSpace: 'nowrap' }}>
                  {fmtDate(r.activity_date)}
                </td>
                <td>
                  <span style={{ background: sc.bg, color: sc.color, padding: '2px 8px', borderRadius: 4, fontSize: 11, fontWeight: 700, textTransform: 'uppercase' }}>
                    {r.source_type}
                  </span>
                </td>
                <td>
                  <span style={{ background: scp.bg, color: scp.color, padding: '2px 8px', borderRadius: 4, fontSize: 11, fontWeight: 700 }}>
                    {scopeLabel(r.scope)}
                  </span>
                </td>
                <td style={{ maxWidth: 160, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap', color: 'var(--gray-700)' }}>
                  {r.category.replace(/_/g, ' ')}
                </td>
                <td style={{ color: 'var(--gray-600, #4b5563)', fontVariantNumeric: 'tabular-nums' }}>
                  {fmtNum(r.activity_value, r.activity_unit)}
                </td>
                <td style={{ fontWeight: 700, color: 'var(--blue)', fontVariantNumeric: 'tabular-nums' }}>
                  {fmtCO2e(r.co2e_kg)}
                </td>
                <td style={{ color: 'var(--gray-400)', fontSize: 12 }}>
                  {r.facility_code || '—'}
                </td>
                <td><StatusBadge status={r.status} /></td>
                <td style={{ whiteSpace: 'nowrap' }}>
                  {r.is_anomaly && <span title={r.anomaly_reason} style={{ cursor: 'help', marginRight: 4 }}>⚠️</span>}
                  {r.is_edited && <span title="Manually edited">✏️</span>}
                </td>
              </tr>
            )
          })}
        </tbody>
      </table>
    </div>
  )
}
