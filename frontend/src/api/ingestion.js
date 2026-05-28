import api from './client'

export const uploadBatch = (sourceType, file) => {
  const form = new FormData()
  form.append('source_type', sourceType)
  form.append('file', file)
  return api.post('/batches/', form)
}

export const getBatches = () => api.get('/batches/')

export const getRecords = (params = {}) => api.get('/records/', { params })

export const getRecord = id => api.get(`/records/${id}/`)

export const reviewRecord = (id, action, note = '') =>
  api.patch(`/records/${id}/`, { action, note })

export const editRecord = (id, fields, note = '') =>
  api.patch(`/records/${id}/`, { action: 'edit', ...fields, note })

export const getDashboardStats = () => api.get('/dashboard/stats/')
