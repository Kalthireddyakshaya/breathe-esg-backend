export const fmtCO2e = kg => {
  if (kg == null) return '—'
  const n = parseFloat(kg)
  if (n >= 1000) return `${(n / 1000).toFixed(2)} tCO₂e`
  return `${n.toFixed(2)} kgCO₂e`
}

export const fmtDate = d => d ? new Date(d).toLocaleDateString('en-GB') : '—'

export const fmtNum = (n, unit = '') =>
  n == null ? '—' : `${parseFloat(n).toLocaleString('en-GB', { maximumFractionDigits: 2 })}${unit ? ' ' + unit : ''}`

export const scopeLabel = s => ({ 1: 'Scope 1', 2: 'Scope 2', 3: 'Scope 3' }[s] || s)

export const sourceLabel = s => ({ sap: 'SAP', utility: 'Utility', travel: 'Travel' }[s] || s)
