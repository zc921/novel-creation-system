import axios, { type AxiosError, type AxiosResponse, type InternalAxiosRequestConfig } from 'axios'

const client = axios.create({
  baseURL: '/api/v1',
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
})

// Request interceptor: attach Bearer token from localStorage
client.interceptors.request.use(
  (config: InternalAxiosRequestConfig) => {
    const token = localStorage.getItem('auth_token')
    if (token && config.headers) {
      config.headers.Authorization = `Bearer ${token}`
    }
    return config
  },
  (error: AxiosError) => {
    return Promise.reject(error)
  },
)

// Response interceptor: unwrap backend BaseResponse and handle errors
client.interceptors.response.use(
  (response: AxiosResponse) => {
    const data = response.data

    // Backend wraps all responses in BaseResponse { code, message, data, timestamp }
    if (data && typeof data.code === 'number') {
      if (data.code >= 200 && data.code < 300) {
        return data
      }
      // Non-2xx code from backend wrapped in 200 HTTP response
      const error = new Error(data.message || '请求失败')
      ;(error as any).response = response
      ;(error as any).code = data.code
      return Promise.reject(error)
    }

    return data
  },
  (error: AxiosError<{ message?: string; detail?: string }>) => {
    const status = error.response?.status
    const message = error.response?.data?.detail || error.response?.data?.message || error.message

    if (status === 401) {
      // Token expired or invalid — clear stored auth and redirect to login
      localStorage.removeItem('auth_token')
      localStorage.removeItem('auth_user')
      if (window.location.pathname !== '/login') {
        window.location.href = '/login'
      }
    }

    const enrichedError = new Error(message)
    ;(enrichedError as any).status = status
    ;(enrichedError as any).response = error.response
    return Promise.reject(enrichedError)
  },
)

export default client
