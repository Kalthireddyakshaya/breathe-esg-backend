import { useState, useEffect } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { getRecord, reviewRecord, editRecord } from '../api/ingestion'
import StatusBadge from '../components/StatusBadge'
import { fmtCO2e, fmtDate, fmtNum, scopeLabel, sourceLabel } from '../utils/formatters'

export default function RecordDetail() {
  const { id } = useParams()
  const nav = useNavigate()
  const [record, setRecord] = useState(null)
  const [note, setNote] = useState('')
  const [loading, setLoading] = useState(false)
  const [editMode, setEditMode] = useState(false)
  const [editFields, setEditFields] = useState({})

  useEffect(() => {
    getRecord(id).then(r => {
      setRecord(r.data)
      setEditFields({
        activity_value: r.data.activity_value,
        co2e_kg: r.data.co2e_kg,
        facility_code: r.data.facility_code,
      })
    })
  }, [id])

  const act = async action => {
    setLoading(true)
    try {
      const { data } = await reviewRecord(id, action, note)
      setRecord(data)
      setNote('')
    } finally { setLoading(false) }
  }

  const saveEdit = async () => {
    setLoading(true)
    try {
      const { data } = await editRecord(id, editFields, note)
      setRecord(data)
      setEditMode(false)
      setNote('')
    } finally { setLoading(false) }
  }

  if (!record) return (
    <div style={{ padding: 48, textAlign: 'center', color: 'var(--gray-400)' }}>
      <div style={{ fontSize: 32, marginBottom: 8 }}>⏳</div>
      Loading record…
    </div>
  )

  const isLocked = record.status === 'approved' || record.status === 'rejected'

  return (
    <div className="page" style={{ maxWidth: 960 }}>
      {/* Back */}
      <button
        onClick={() => nav(-1)}
        style={{ background: 'none', border: 'none', color: 'var(--blue)', cursor: 'pointer', fontSize: 13, fontWeight: 600, marginBottom: 20, padding: 0, display: 'flex', alignItems: 'center', gap: 4 }}
      >
        ← Back to Dashboard
      </button>

      {/* Header */}
      <div style={{ display: 'flex', alignItems: 'center', gap: 12, marginBottom: 20, flexWrap: 'wrap' }}>
        <h1 style={{ fontSize: 20, fontWeight: 800, color: 'var(--gray-900)' }}>Record #{record.id}</h1>
        <StatusBadge status={record.status} />
        {record.is_anomaly && (
          <span className="badge" style={{ background: 'var(--red-light)', color: 'var(--red)', border: '1px solid #fecaca' }}>
            ⚠️ Anomaly
          </span>
        )}
        {record.is_edited && (
          <span className="badge" style={{ background: 'var(--amber-light)', color: 'var(--amber)', border: '1px solid #fde68a' }}>
            ✏️ Edited
          </span>
        )}
        {isLocked && (
          <span className="badge" style={{ background: 'var(--gray-100)', color: 'var(--gray-500)', border: '1px solid var(--gray-200)' }}>
            🔒 Locked
          </span>
        )}
      </div>

      {/* Anomaly Alert */}
      {record.is_anomaly && (
        <div className="alert alert-red">
          <strong>Anomaly detected:</strong> {record.anomaly_reason}
        </div>
      )}

      {/* Reviewed by */}
      {record.reviewed_by_name && (
        <div className="alert alert-green">
          Reviewed by <strong>{record.reviewed_by_name}</strong> on {fmtDate(record.reviewed_at)}
          {record.review_note && <> — "{record.review_note}"</>}
        </div>
      )}

      {/* Two-column layout */}
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 20, marginBottom: 20 }}>

        {/* Normalized Data */}
        <div className="section-card">
          <div className="section-title">Normalized Data</div>
          {[
            ['Source', sourceLabel(record.source_type)],
            ['Scope', scopeLabel(record.scope)],
            ['Category', record.category],
            ['Date', fmtDate(record.activity_date)],
            record.period_start && ['Period', `${fmtDate(record.period_start)} → ${fmtDate(record.period_end)}`],
          ].filter(Boolean).map(([label, value]) => (
            <div key={label} className="detail-row">
              <span className="detail-label">{label}</span>
              <span className="detail-value">{value}</span>
            </div>
          ))}

          {editMode ? (
            <>
              {[
                ['Activity Value', 'activity_value'],
                ['CO₂e (kg)', 'co2e_kg'],
                ['Facility Code', 'facility_code'],
              ].map(([label, field]) => (
                <div key={field} className="detail-row">
                  <span className="detail-label">{label}</span>
                  <input
                    value={editFields[field] || ''}
                    onChange={e => setEditFields(p => ({ ...p, [field]: e.target.value }))}
                    className="input"
                    style={{ width: 150, padding: '4px 8px', fontSize: 13 }}
                  />
                </div>
              ))}
              <div className="detail-row">
                <span className="detail-label">Unit</span>
                <span className="detail-value">{record.activity_unit}</span>
              </div>
            </>
          ) : (
            <>
              <div className="detail-row">
                <span className="detail-label">Activity</span>
                <span className="detail-value">{fmtNum(record.activity_value, record.activity_unit)}</span>
              </div>
              <div className="detail-row">
                <span className="detail-label">CO₂e</span>
                <span className="detail-value" style={{ fontWeight: 800, color: 'var(--blue)', fontSize: 15 }}>
                  {fmtCO2e(record.co2e_kg)}
                </span>
              </div>
              <div className="detail-row">
                <span className="detail-label">Emission Factor</span>
                <span className="detail-value" style={{ fontSize: 12, color: 'var(--gray-500)' }}>
                  {record.emission_factor ? `${record.emission_factor} · ${record.emission_factor_source}` : '—'}
                </span>
              </div>
              <div className="detail-row">
                <span className="detail-label">Facility</span>
                <span className="detail-value">{record.facility_code || '—'}</span>
              </div>
            </>
          )}
        </div>

        {/* Raw Source Data */}
        <div className="section-card">
          <div className="section-title">Raw Source Data</div>
          <pre style={{
            background: 'var(--gray-50)',
            borderRadius: 6,
            padding: 14,
            fontSize: 11,
            overflow: 'auto',
            maxHeight: 320,
            color: 'var(--gray-700)',
            lineHeight: 1.6,
            border: '1px solid var(--gray-100)',
          }}>
            {JSON.stringify(record.raw_data, null, 2)}
          </pre>
        </div>
      </div>

      {/* Review Actions */}
      {!isLocked && (
        <div className="section-card">
          <div className="section-title">Review Actions</div>
          <textarea
            value={note}
            onChange={e => setNote(e.target.value)}
            placeholder="Add a note (optional)…"
            rows={2}
            className="input"
            style={{ marginBottom: 14, resize: 'vertical' }}
          />
          {editMode ? (
            <div style={{ display: 'flex', gap: 8 }}>
              <button className="btn btn-primary" onClick={saveEdit} disabled={loading}>
                💾 Save Changes
              </button>
              <button className="btn btn-ghost" onClick={() => setEditMode(false)}>
                Cancel
              </button>
            </div>
          ) : (
            <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
              <button className="btn btn-success" onClick={() => act('approve')} disabled={loading}>
                ✓ Approve
              </button>
              <button className="btn btn-danger" onClick={() => act('reject')} disabled={loading}>
                ✗ Reject
              </button>
              <button className="btn btn-warning" onClick={() => act('flag')} disabled={loading}>
                ⚑ Flag for Review
              </button>
              <button className="btn btn-ghost" onClick={() => setEditMode(true)}>
                ✏️ Edit Values
              </button>
            </div>
          )}
        </div>
      )}

      {isLocked && (
        <div style={{ color: 'var(--gray-400)', fontSize: 13, fontStyle: 'italic', textAlign: 'center', padding: 16 }}>
          🔒 This record is {record.status} and locked for audit. No further changes allowed.
        </div>
      )}
    </div>
  )
}
