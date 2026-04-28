import axios, { type AxiosInstance } from 'axios'

const instance: AxiosInstance = axios.create({
  baseURL: '/api',
  timeout: 10000,
  headers: {
    'Content-Type': 'application/json'
  }
})

instance.interceptors.request.use((config) => {
  const token = localStorage.getItem('token')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

instance.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('token')
      localStorage.removeItem('username')
      window.location.href = '/login'
    }
    return Promise.reject(error)
  }
)

export default {
  async login(username: string, password: string) {
    const response = await instance.post('/login', { username, password })
    return response.data
  },

  async register(username: string, password: string) {
    const response = await instance.post('/register', { username, password })
    return response.data
  },

  async throwBottle(content: string) {
    const response = await instance.post('/throw', { content })
    return response.data
  },

  async fishBottle() {
    const response = await instance.get('/fish')
    return response.data
  },

  async getStats() {
    const response = await instance.get('/stats')
    return response.data
  }
}
