import { ref } from 'vue'

const TOKEN_KEY = 'user_token'
const USER_DATA_KEY = 'user_data'

const userToken = ref(localStorage.getItem(TOKEN_KEY) || null)
const userData = ref(JSON.parse(localStorage.getItem(USER_DATA_KEY) || 'null'))

export function useAuthToken() {
  const setToken = (token, userInfo = null) => {
    userToken.value = token
    localStorage.setItem(TOKEN_KEY, token)
    
    if (userInfo) {
      userData.value = userInfo
      localStorage.setItem(USER_DATA_KEY, JSON.stringify(userInfo))
    }
  }

  const getToken = () => {
    return userToken.value
  }

  const getUserData = () => {
    return userData.value
  }

  const clearToken = () => {
    userToken.value = null
    userData.value = null
    localStorage.removeItem(TOKEN_KEY)
    localStorage.removeItem(USER_DATA_KEY)
  }

  const isAuthenticated = () => {
    return !!userToken.value
  }

  return {
    userToken,
    userData,
    setToken,
    getToken,
    getUserData,
    clearToken,
    isAuthenticated
  }
} 