import { ref, computed } from 'vue'
import { useAuthToken } from './useAuthToken'

const { userToken, userData, isAuthenticated } = useAuthToken()

// Computed properties that automatically update when token/userData changes
const isLogin = computed(() => isAuthenticated())
const currentUser = computed(() => userData.value?.username || null)

export function useLoginState() {
  return {
    isLogin,
    currentUser,
    userToken,
    userData
  }
} 