import axios from 'axios'
import api from './client'

// Localhost ki badhulu direct ga mee live Render backend URL ni ikkada primary ga pettam
const BASE = "https://breathe-esg-5i0m.onrender.com/api"

export const login = async (username, password) => {
  const { data } = await axios.post(`${BASE}/auth/token/`, { username, password })
  localStorage.setItem('access_token', data.access)
  localStorage.setItem('refresh_token', data.refresh)
  return data
}

export const logout = () => {
  localStorage.removeItem('access_token')
  localStorage.removeItem('refresh_token')
}

export const getMe = () => api.get('/auth/me/')