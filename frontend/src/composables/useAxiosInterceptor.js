import axios from 'axios'
import { useAuthToken } from './useAuthToken'

export function setupAxiosInterceptor() {
  const { getToken, clearToken } = useAuthToken()

  // Request interceptor to add token to all requests
  axios.interceptors.request.use(
    (config) => {
      const token = getToken()
      if (token) {
        config.headers.Authorization = `Token ${token}`
      }
      return config
    },
    (error) => {
      return Promise.reject(error)
    }
  )

  // Response interceptor to handle token expiration
  axios.interceptors.response.use(
    (response) => {
      return response
    },
    (error) => {
      // If we get a 401 (Unauthorized) response, clear the token
      if (error.response?.status === 401) {
        clearToken()
        // Don't automatically reload - let components handle the state change
        console.log('Token cleared due to 401 response')
      }
      return Promise.reject(error)
    }
  )
} 