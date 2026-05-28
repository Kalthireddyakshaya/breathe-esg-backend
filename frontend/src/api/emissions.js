import axios from 'axios'
import api from './client'

const BASE = import.meta.env.VITE_API_URL || '/api'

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
