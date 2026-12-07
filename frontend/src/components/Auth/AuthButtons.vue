<template>
  <div class="flex items-center space-x-4">
    <!-- Show these buttons when not logged in -->
    <template v-if="!isLogin">
      <button
        @click="openModal('signin')"
        class="px-4 py-2 text-sm font-medium rounded-full border border-slate-300 text-slate-700 
              hover:bg-slate-50 hover:text-slate-900 
              focus:outline-none focus-visible:ring-2 focus-visible:ring-slate-400/60 
              transition-all duration-200 ease-out 
              hover:scale-105 active:scale-95"
      >
        登录
      </button>
          <button
        @click="openModal('signup')"
        class="px-4 py-2 text-sm font-semibold rounded-full 
              bg-[#0B5FFF] hover:bg-[#0A53E4] text-white 
              shadow-sm hover:shadow-md 
              focus:outline-none focus-visible:ring-2 focus-visible:ring-[#0B5FFF]/50 
              transition-all duration-200 ease-out 
              hover:scale-105 active:scale-95"
      >
        注册
      </button>
    </template>

    <!-- Show username and sign out button when logged in -->
    <template v-else>
      <span class="text-secondary">欢迎，{{ currentUser }}</span>
      <button
        @click="handleSignOut"
        class="text-red-600 hover:text-red-700 font-medium transition-colors duration-200"
      >
        退出登录
      </button>
    </template>

    <!-- Auth Modal -->
    <div v-if="showModal" class="fixed inset-0 bg-secondary/50 backdrop-blur-sm flex items-center justify-center z-50">
      <div class="bg-white rounded-xl p-8 max-w-md w-full mx-4 shadow-2xl">
        <div class="flex justify-between items-center mb-8">
          <div class="flex space-x-6">
            <button 
              @click="activeForm = 'signin'"
              class="text-lg font-display font-semibold transition-colors duration-200"
              :class="activeForm === 'signin' ? 'text-primary border-b-2 border-primary' : 'text-secondary hover:text-primary'"
            >
              登录
            </button>
            <button 
              @click="activeForm = 'signup'"
              class="text-lg font-display font-semibold transition-colors duration-200"
              :class="activeForm === 'signup' ? 'text-primary border-b-2 border-primary' : 'text-secondary hover:text-primary'"
            >
              注册
            </button>
          </div>
          <button @click="showModal = false" class="text-secondary hover:text-primary transition-colors duration-200">
            <svg class="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>

<!-- 登录 Form -->
<form v-if="activeForm === 'signin'" @submit.prevent="handleSignIn" class="space-y-5">
  <!-- Email -->
  <div class="relative">
    <input
      v-model="signInIdentifier"
      type="text"
      required
      id="signin-identifier"
      class="peer w-full px-3 pt-5 pb-2 text-sm border border-slate-300 rounded-md placeholder-transparent
             focus:border-[#0B5FFF] focus:ring-2 focus:ring-[#0B5FFF]/20 outline-none transition-all"
      placeholder="Email or Username"
    />
    <label for="signin-identifier"
      class="absolute left-3 top-2.5 text-slate-500 text-xs transition-all peer-placeholder-shown:top-3.5 peer-placeholder-shown:text-slate-400 peer-placeholder-shown:text-sm peer-focus:top-2.5 peer-focus:text-xs peer-focus:text-[#0B5FFF]"
    >
      Email or Username
    </label>
  </div>

  <!-- Password -->
  <div class="relative">
    <input
      v-model="signInPassword"
      type="password"
      required
      id="signin-password"
      class="peer w-full px-3 pt-5 pb-2 text-sm border border-slate-300 rounded-md placeholder-transparent
             focus:border-[#0B5FFF] focus:ring-2 focus:ring-[#0B5FFF]/20 outline-none transition-all"
      placeholder="密码"
    />
    <label for="signin-password"
      class="absolute left-3 top-2.5 text-slate-500 text-xs transition-all peer-placeholder-shown:top-3.5 peer-placeholder-shown:text-slate-400 peer-placeholder-shown:text-sm peer-focus:top-2.5 peer-focus:text-xs peer-focus:text-[#0B5FFF]"
    >
      密码
    </label>
  </div>

  <!-- Submit -->
  <button
    type="submit"
    class="w-full px-4 py-2 text-sm font-semibold rounded-md 
           bg-[#0B5FFF] hover:bg-[#0A53E4] text-white 
           shadow-sm hover:shadow-md 
           focus:outline-none focus-visible:ring-2 focus-visible:ring-[#0B5FFF]/50 
           transition-all duration-200 ease-out hover:scale-[1.02] active:scale-95"
  >
    登录
  </button>

  <!-- Switch to 注册 -->
  <p class="text-center text-sm text-slate-600">
    还没有账户？
    <button 
      type="button"
      @click="activeForm = 'signup'"
      class="text-[#0B5FFF] hover:text-[#0A53E4] font-medium transition-colors"
    >
      注册
    </button>
  </p>
</form>

<!-- 注册 Form -->
<form v-else @submit.prevent="handleSignUp" class="space-y-5">
  <!-- Email -->
  <div class="relative">
    <input
      v-model="signUpEmail"
      type="text"
      required
      id="signup-email"
      class="peer w-full px-3 pt-5 pb-2 text-sm border border-slate-300 rounded-md placeholder-transparent
             focus:border-[#0B5FFF] focus:ring-2 focus:ring-[#0B5FFF]/20 outline-none transition-all"
      placeholder="Email"
    />
    <label for="signup-email"
      class="absolute left-3 top-2.5 text-slate-500 text-xs transition-all peer-placeholder-shown:top-3.5 peer-placeholder-shown:text-slate-400 peer-placeholder-shown:text-sm peer-focus:top-2.5 peer-focus:text-xs peer-focus:text-[#0B5FFF]"
    >
      Email
    </label>
  </div>

  <!-- Password -->
  <div class="relative">
    <input
      v-model="signUpPassword"
      type="password"
      required
      id="signup-password"
      class="peer w-full px-3 pt-5 pb-2 text-sm border border-slate-300 rounded-md placeholder-transparent
             focus:border-[#0B5FFF] focus:ring-2 focus:ring-[#0B5FFF]/20 outline-none transition-all"
      placeholder="密码"
    />
    <label for="signup-password"
      class="absolute left-3 top-2.5 text-slate-500 text-xs transition-all peer-placeholder-shown:top-3.5 peer-placeholder-shown:text-slate-400 peer-placeholder-shown:text-sm peer-focus:top-2.5 peer-focus:text-xs peer-focus:text-[#0B5FFF]"
    >
      密码
    </label>
  </div>

  <!-- Confirm Password -->
  <div class="relative">
    <input
      v-model="signUpPasswordConfirm"
      type="password"
      required
      id="signup-password-confirm"
      class="peer w-full px-3 pt-5 pb-2 text-sm border border-slate-300 rounded-md placeholder-transparent
             focus:border-[#0B5FFF] focus:ring-2 focus:ring-[#0B5FFF]/20 outline-none transition-all"
      placeholder="确认密码"
    />
    <label for="signup-password-confirm"
      class="absolute left-3 top-2.5 text-slate-500 text-xs transition-all peer-placeholder-shown:top-3.5 peer-placeholder-shown:text-slate-400 peer-placeholder-shown:text-sm peer-focus:top-2.5 peer-focus:text-xs peer-focus:text-[#0B5FFF]"
    >
      确认密码
    </label>
  </div>

  <!-- Submit -->
  <button
    type="submit"
    class="w-full px-4 py-2 text-sm font-semibold rounded-md 
           bg-[#0B5FFF] hover:bg-[#0A53E4] text-white 
           shadow-sm hover:shadow-md 
           focus:outline-none focus-visible:ring-2 focus-visible:ring-[#0B5FFF]/50 
           transition-all duration-200 ease-out hover:scale-[1.02] active:scale-95"
  >
    注册
  </button>

  <!-- Switch to 登录 -->
  <p class="text-center text-sm text-slate-600">
    已经有账户？
    <button 
      type="button"
      @click="activeForm = 'signin'"
      class="text-[#0B5FFF] hover:text-[#0A53E4] font-medium transition-colors"
    >
      登录
    </button>
  </p>
</form>

      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import axios from 'axios'
import { useLoginState } from '../../composables/useLoginState'
import { useAuthToken } from '../../composables/useAuthToken'

const { isLogin, currentUser } = useLoginState()
const { setToken, clearToken } = useAuthToken()
const showModal = ref(false)
const activeForm = ref('signin')
const signInIdentifier = ref('')
const signInPassword = ref('')
const signUpEmail = ref('')
const signUpPassword = ref('')
const signUpPasswordConfirm = ref('')
const signUpUserGroup = ref('normal_user')

const openModal = (type) => {
  activeForm.value = type
  showModal.value = true
}

const handleSignIn = async () => {
  try {
    const response = await axios.post('/api/login', {
      username: signInIdentifier.value,
      password: signInPassword.value
    })
    if (response.data.code === 200) {
      // Store the token and user data
      setToken(response.data.data.user_token, response.data.data)
      showModal.value = false
      resetForms()
    } else {
      alert(response.data.message || '用户名或密码错误')
    }
  } catch (error) {
    if (error.response?.data?.errors) {
      alert(JSON.stringify(error.response.data.errors))
    } else {
      alert(error.response?.data?.message || '登录错误')
    }
    console.error('登录错误:', error)
  }
}

const handleSignUp = async () => {
  try {
    const response = await axios.post('/api/register', {
      username: signUpEmail.value,
      email: signUpEmail.value, // assuming email/username is the same field in your UI
      password: signUpPassword.value,
      password_confirm: signUpPasswordConfirm.value,
      user_group: signUpUserGroup.value
    })
    if (response.data.code === 200) {
      // Auto-login after successful registration
      await handleSignInAfterRegister()
      showModal.value = false
      resetForms()
    } else {
      alert(response.data.message || '注册失败')
    }
  } catch (error) {
    if (error.response?.data?.errors) {
      alert(JSON.stringify(error.response.data.errors))
    } else {
      alert(error.response?.data?.message || '注册错误')
    }
    console.error('注册错误:', error)
  }
}

const handleSignInAfterRegister = async () => {
  try {
    const response = await axios.post('/api/login', {
      username: signUpEmail.value,
      password: signUpPassword.value
    })
    if (response.data.code === 200) {
      // Store the token and user data
      setToken(response.data.data.user_token, response.data.data)
    }
  } catch (error) {
    // Ignore error, already handled in 注册
  }
}

const handleSignOut = async () => {
  try {
    const response = await axios.post('/api/logout', {})
    if (response.data.code === 200) {
      clearToken()
    } else {
      alert(response.data.message || '退出登录失败')
    }
  } catch (error) {
    alert(error.response?.data?.message || '退出登录错误')
    console.error('退出登录错误:', error)
  }
}

const resetForms = () => {
  signInIdentifier.value = ''
  signInPassword.value = ''
  signUpEmail.value = ''
  signUpPassword.value = ''
  signUpPasswordConfirm.value = ''
  signUpUserGroup.value = ''
}

onMounted(async () => {
  // Check if we have a stored token, if so, verify it with the server
  const { getToken, getUserData } = useAuthToken()
  const token = getToken()
  const storedUserData = getUserData()

  if (token && storedUserData) {
    try {
      const axiosConfig = token ? { headers: { 'Authorization': `Token ${token}` } } : {};
      const response = await axios.get('/api/auth-status', axiosConfig)

      if (response.data.code === 200 && response.data.data.is_authenticated) {

      } else {
        // Token is invalid, clear it
        clearToken()
      }
    } catch (error) {
      clearToken()
    }
  }
})
</script> 