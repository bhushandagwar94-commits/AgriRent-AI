import axios from 'axios'

export const API_BASE_URL = (
  import.meta.env.VITE_API_URL ||
  import.meta.env.VITE_API_BASE_URL ||
  ''
).replace(/\/+$/, '')

const api = axios.create({
  baseURL: API_BASE_URL,
  // Allow up to 65s for Render free-tier cold-start wakeups (~30-50s)
  timeout: 65000,
})

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('agrirent_token')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

api.interceptors.response.use(
  (response) => {
    if (typeof window !== 'undefined') {
      window.dispatchEvent(new CustomEvent('agrirent:backend-ok'))
    }
    return response
  },
  (error) => {
    if (typeof window !== 'undefined') {
      // Only treat network/gateway failures (no response or 502/503/504) as potential server unavailability,
      // never normal 4xx/500 application errors.
      const status = error?.response?.status
      const isNetworkFailure = !error?.response || status === 502 || status === 503 || status === 504
      if (isNetworkFailure) {
        window.dispatchEvent(
          new CustomEvent('agrirent:network-issue', {
            detail: { online: navigator.onLine, status: status || 0 },
          })
        )
      }
    }
    return Promise.reject(error)
  }
)

export default api
