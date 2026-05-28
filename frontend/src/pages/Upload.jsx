import { useState, useEffect } from 'react'
import UploadCard from '../components/UploadCard'
import StatusBadge from '../components/StatusBadge'
import { getBatches } from '../api/ingestion'
import { fmtDate } from '../utils/formatters'

export default function Upload() {
  const [batches, setBatches] = useState([])

  const loadBatches = () => getBatches().then(r => setBatches(r.data))
  useEffect(() => { loadBatches() }, [])

  return (
    <div className="page">
      <div className="page-title">Upload Data</div>
      <div className="page-subtitle">
        Upload files from each source. Records are parsed, normalized, and queued for review automatically.
      </div>

      {/* Upload Cards */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))', gap: 20, marginBottom: 40 }}>
        {['sap', 'utility', 'travel'].map(src => (
          <UploadCard key={src} sourceType={src} onUploaded={loadBatches} />
        ))}
      </div>

      {/* Batch History */}
      <div style={{ fontSize: 16, fontWeight: 700, color: 'var(--gray-900)', marginBottom: 16 }}>
        Ingestion History
      </div>

      <div className="card" style={{ overflow: 'hidden' }}>
        {batches.length === 0 ? (
          <div style={{ padding: 40, textAlign: 'center', color: 'var(--gray-400)' }}>
            <div style={{ fontSize: 32, marginBottom: 8 }}>📂</div>
            <div style={{ fontSize: 14 }}>No batches yet. Upload a file above to get started.</div>
          </div>
        ) : (
          <table className="data-table">
            <thead>
              <tr>
                {['ID', 'Source', 'File', 'Rows', 'Errors', 'Status', 'Uploaded by', 'Date'].map(h => (
                  <th key={h}>{h}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {batches.map(b => (
                <tr key={b.id} style={{ cursor: 'default' }}>
                  <td style={{ color: 'var(--gray-400)', fontWeight: 600 }}>#{b.id}</td>
                  <td>
                    <span style={{
                      background: { sap: '#eff6ff', utility: '#f0fdf4', travel: '#fdf4ff' }[b.source_type],
                      color: { sap: '#1d4ed8', utility: '#065f46', travel: '#7c3aed' }[b.source_type],
                      padding: '2px 8px', borderRadius: 4, fontSize: 11, fontWeight: 700, textTransform: 'uppercase'
                    }}>
                      {b.source_type}
                    </span>
                  </td>
                  <td style={{ maxWidth: 220, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap', color: 'var(--gray-700)' }}>
                    {b.file_name}
                  </td>
                  <td style={{ fontWeight: 600 }}>{b.row_count}</td>
                  <td style={{ color: b.error_count > 0 ? 'var(--red)' : 'var(--green)', fontWeight: 600 }}>
                    {b.error_count}
                  </td>
                  <td><StatusBadge status={b.status} /></td>
                  <td style={{ color: 'var(--gray-500)' }}>{b.uploaded_by_name || '—'}</td>
                  <td style={{ color: 'var(--gray-400)', fontSize: 12 }}>{fmtDate(b.created_at)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  )
}
