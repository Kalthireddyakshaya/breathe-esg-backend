const CONFIG = {
  pending:    { bg: '#fffbeb', color: '#d97706', dot: '#f59e0b' },
  flagged:    { bg: '#fef2f2', color: '#dc2626', dot: '#ef4444' },
  approved:   { bg: '#f0fdf4', color: '#065f46', dot: '#10b981' },
  rejected:   { bg: '#f9fafb', color: '#6b7280', dot: '#9ca3af' },
  done:       { bg: '#f0fdf4', color: '#065f46', dot: '#10b981' },
  failed:     { bg: '#fef2f2', color: '#dc2626', dot: '#ef4444' },
  processing: { bg: '#eff6ff', color: '#1d4ed8', dot: '#3b82f6' },
}

export default function StatusBadge({ status }) {
  const c = CONFIG[status] || { bg: '#f9fafb', color: '#6b7280', dot: '#9ca3af' }
  return (
    <span style={{
      display: 'inline-flex',
      alignItems: 'center',
      gap: 5,
      background: c.bg,
      color: c.color,
      padding: '3px 10px',
      borderRadius: 20,
      fontSize: 11,
      fontWeight: 700,
      textTransform: 'capitalize',
      whiteSpace: 'nowrap',
    }}>
      <span style={{ width: 6, height: 6, borderRadius: '50%', background: c.dot, flexShrink: 0 }} />
      {status}
    </span>
  )
}
