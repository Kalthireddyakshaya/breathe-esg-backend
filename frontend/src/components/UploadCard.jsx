import { useState, useRef } from 'react'
import { uploadBatch } from '../api/ingestion'
import StatusBadge from './StatusBadge'

const SOURCE_INFO = {
  sap: {
    label: 'SAP Export',
    desc: 'ME2M / MB51 flat-file CSV — fuel & procurement data',
    icon: '🏭',
    color: '#1d4ed8',
    bg: '#eff6ff',
    accept: '.csv,.txt',
  },
  utility: {
    label: 'Utility Portal CSV',
    desc: 'Green Button or billing portal export — electricity by meter',
    icon: '⚡',
    color: '#065f46',
    bg: '#f0fdf4',
    accept: '.csv',
  },
  travel: {
    label: 'Travel Platform CSV',
    desc: 'Concur SAE or Navan export — flights, hotels, ground transport',
    icon: '✈️',
    color: '#7c3aed',
    bg: '#fdf4ff',
    accept: '.csv',
  },
}

export default function UploadCard({ sourceType, onUploaded }) {
  const info = SOURCE_INFO[sourceType]
  const [state, setState] = useState('idle')
  const [result, setResult] = useState(null)
  const [error, setError] = useState('')
  const inputRef = useRef()

  const handleFile = async e => {
    const file = e.target.files[0]
    if (!file) return
    setState('uploading')
    setError('')
    try {
      const { data } = await uploadBatch(sourceType, file)
      setResult(data)
      setState('done')
      onUploaded && onUploaded(data)
    } catch (err) {
      setError(err.response?.data?.error || 'Upload failed')
      setState('error')
    }
    e.target.value = ''
  }

  return (
    <div className="card" style={{ padding: 24, display: 'flex', flexDirection: 'column', gap: 16 }}>
      {/* Header */}
      <div style={{ display: 'flex', alignItems: 'flex-start', gap: 14 }}>
        <div style={{
          width: 44, height: 44, borderRadius: 10,
          background: info.bg, display: 'flex', alignItems: 'center',
          justifyContent: 'center', fontSize: 22, flexShrink: 0,
        }}>
          {info.icon}
        </div>
        <div>
          <div style={{ fontWeight: 700, fontSize: 14, color: 'var(--gray-900)', marginBottom: 3 }}>
            {info.label}
          </div>
          <div style={{ fontSize: 12, color: 'var(--gray-500)', lineHeight: 1.4 }}>
            {info.desc}
          </div>
        </div>
      </div>

      {/* Upload button */}
      <button
        onClick={() => inputRef.current.click()}
        disabled={state === 'uploading'}
        style={{
          background: state === 'uploading' ? 'var(--gray-100)' : info.bg,
          color: state === 'uploading' ? 'var(--gray-400)' : info.color,
          border: `2px dashed ${state === 'uploading' ? 'var(--gray-200)' : info.color + '44'}`,
          borderRadius: 8,
          padding: '14px 0',
          cursor: state === 'uploading' ? 'not-allowed' : 'pointer',
          fontSize: 13,
          fontWeight: 600,
          transition: 'all 0.15s',
          textAlign: 'center',
        }}
      >
        {state === 'uploading' ? '⏳ Processing…' : '📁 Click to upload CSV'}
      </button>
      <input ref={inputRef} type="file" accept={info.accept} onChange={handleFile} style={{ display: 'none' }} />

      {/* Result */}
      {state === 'done' && result && (
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '10px 14px', background: 'var(--green-light)', borderRadius: 6, border: '1px solid #bbf7d0' }}>
          <div>
            <StatusBadge status={result.status} />
          </div>
          <div style={{ fontSize: 12, color: 'var(--gray-700)', fontWeight: 600 }}>
            {result.row_count} rows · <span style={{ color: result.error_count > 0 ? 'var(--red)' : 'var(--green)' }}>{result.error_count} errors</span>
          </div>
        </div>
      )}
      {state === 'error' && (
        <div className="alert alert-red" style={{ margin: 0 }}>{error}</div>
      )}
    </div>
  )
}
