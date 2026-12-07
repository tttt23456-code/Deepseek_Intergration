<template>
  
  <div class="mx-auto px-4 w-[900px] pb-20">
    <h1 class="z-10 relative text-center mt-[120px]">数据驱动，决策加速</h1>
    <h2 class="z-10 relative text-center">用智能洞察，精准把握私募市场的先机</h2>
    <SearchBar class="mb-[100px]" :rag="ragActive" :sql="sqlActive" :showButtons="true" @submit_search="handleSearchSubmit" @rag-click="handleRagClick" @sql-click="handleSqlClick" />
    <div v-for="(news, idx) in visibleNews" class="mt-5 z10 relative" :key="idx">
      <NewsBlock :news="news" />
    </div>
    <div v-if="loading" class="flex justify-center py-4">
      <svg class="animate-spin h-8 w-8 text-gray-500" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
        <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle>
        <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8z"></path>
      </svg>
    </div>
    <!-- Full-width bottom bar for no more news -->
    <div v-if="newsStore.reachedLimit && visibleNews.length > 0"
         class="fixed left-0 bottom-0 w-full z-50 flex flex-col items-center justify-center"
         style="pointer-events: none;">
      <div class="w-full bg-black bg-opacity-80 text-white text-center py-4 flex flex-col items-center"
           style="pointer-events: auto;">
        <template v-if="!isLogin">
          <div class="mb-2">请注册或登录以查看更多新闻</div>
          <div class="flex gap-4">
            <button class="px-4 py-2 rounded bg-white bg-opacity-90 text-black font-semibold hover:bg-opacity-100 transition" @click="openModal('signup')">注册</button>
            <button class="px-4 py-2 rounded bg-white bg-opacity-90 text-black font-semibold hover:bg-opacity-100 transition" @click="openModal('signin')">登录</button>
          </div>
        </template>
        <template v-else>
          <div>没有更多新闻…</div>
        </template>
      </div>
    </div>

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
        <form v-if="activeForm === 'signin'" @submit.prevent="handleSignIn" class="space-y-6">
          <div>
            <label class="block text-sm font-medium text-secondary mb-1">邮箱/用户名</label>
            <input
              v-model="signInIdentifier"
              type="text"
              required
              class="w-full px-4 py-2 rounded-lg border border-neutral-300 focus:border-primary focus:ring-2 focus:ring-primary/20 outline-none transition-all duration-200"
              placeholder="请输入邮箱或用户名"
            />
          </div>
          <div>
            <label class="block text-sm font-medium text-secondary mb-1">密码</label>
            <input
              v-model="signInPassword"
              type="password"
              required
              class="w-full px-4 py-2 rounded-lg border border-neutral-300 focus:border-primary focus:ring-2 focus:ring-primary/20 outline-none transition-all duration-200"
              placeholder="请输入密码"
            />
          </div>
          <button
            type="submit"
            class="btn-primary w-full"
          >
            登录
          </button>
          <p class="text-center text-sm text-neutral-600">
            还没有账户？ 
            <button 
              type="button"
              @click="activeForm = 'signup'"
              class="text-primary hover:text-primary-dark font-medium transition-colors duration-200"
            >
              注册
            </button>
          </p>
        </form>

        <!-- 注册 Form -->
        <form v-else @submit.prevent="handleSignUp" class="space-y-6">
          <div>
            <label class="block text-sm font-medium text-secondary mb-1">邮箱/用户名</label>
            <input
              v-model="signUpEmail"
              type="text"
              required
              class="w-full px-4 py-2 rounded-lg border border-neutral-300 focus:border-primary focus:ring-2 focus:ring-primary/20 outline-none transition-all duration-200"
              placeholder="请输入用户名或邮箱"
            />
          </div>
          <div>
            <label class="block text-sm font-medium text-secondary mb-1">密码</label>
            <input
              v-model="signUpPassword"
              type="password"
              required
              class="w-full px-4 py-2 rounded-lg border border-neutral-300 focus:border-primary focus:ring-2 focus:ring-primary/20 outline-none transition-all duration-200"
              placeholder="Create a password"
            />
          </div>
          <div>
            <label class="block text-sm font-medium text-secondary mb-1">确认密码</label>
            <input
              v-model="signUpPasswordConfirm"
              type="password"
              required
              class="w-full px-4 py-2 rounded-lg border border-neutral-300 focus:border-primary focus:ring-2 focus:ring-primary/20 outline-none transition-all duration-200"
              placeholder="Confirm your password"
            />
          </div>

          <button
            type="submit"
            class="btn-primary w-full"
          >
            注册
          </button>
          <p class="text-center text-sm text-neutral-600">
            已经有账户？ 
            <button 
              type="button"
              @click="activeForm = 'signin'"
              class="text-primary hover:text-primary-dark font-medium transition-colors duration-200"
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
import { ref, onMounted, onUnmounted } from "vue";
import { useNewsStore } from '../composables/useNewsStore';
import NewsBlock from '../components/NewsBlock.vue';
import SearchBar from '../components/SearchBar.vue';
import { useLoginState } from '../composables/useLoginState';
import { useAuthToken } from '../composables/useAuthToken';
import axios from 'axios';

const ragActive = ref(true);
const sqlActive = ref(false);

const handleRagClick = () => {
  ragActive.value = true;
  sqlActive.value = false;
};

const handleSqlClick = () => {
  ragActive.value = false;
  sqlActive.value = true;
};

const newsStore = useNewsStore();
const { isLogin, currentUser } = useLoginState();
const { setToken, getToken } = useAuthToken();

const loading = ref(false);
const visibleNews = ref([]);
const showModal = ref(false);
const activeForm = ref('signin');
const signInIdentifier = ref('');
const signInPassword = ref('');
const signUpEmail = ref('');
const signUpPassword = ref('');
const signUpPasswordConfirm = ref('');
const signUpUserGroup = ref('normal_user');

const openModal = (type) => {
  activeForm.value = type;
  showModal.value = true;
};

function getCSRFToken() {
  const name = 'csrftoken'
  const cookies = document.cookie.split(';')
  for (let i = 0; i < cookies.length; i++) {
    const cookie = cookies[i].trim()
    if (cookie.startsWith(name + '=')) {
      return decodeURIComponent(cookie.substring(name.length + 1))
    }
  }
  return ''
}

const handleSignIn = async () => {
  try {
    const response = await axios.post('/api/login', {
      username: signInIdentifier.value,
      password: signInPassword.value
    })
    if (response.data.code === 200) {
      setToken(response.data.data.user_token, response.data.data)
      showModal.value = false
      resetForms()
      newsStore.resetLimit()
      updateVisibleNews()
      if ((window.innerHeight + window.scrollY) >= document.body.offsetHeight - 2) {
        loadMore()
      }
    } else {
      alert(response.data.message || '用户名或密码错误')
    }
  } catch (error) {
    if (error.response?.data?.errors) {
      alert(JSON.stringify(error.response.data.errors))
    } else {
      alert(error.response?.data?.message || '登录 error')
    }
    console.error('登录 error:', error)
  }
}

const handleSignUp = async () => {
  try {
    const response = await axios.post('/api/register', {
      username: signUpEmail.value,
      email: signUpEmail.value,
      password: signUpPassword.value,
      password_confirm: signUpPasswordConfirm.value,
      user_group: signUpUserGroup.value
    })
    if (response.data.code === 200) {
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
      alert(error.response?.data?.message || '注册 error')
    }
    console.error('注册 error:', error)
  }
}

const handleSignInAfterRegister = async () => {
  try {
    const response = await axios.post('/api/login', {
      username: signUpEmail.value,
      password: signUpPassword.value
    })
    if (response.data.code === 200) {
      setToken(response.data.data.user_token, response.data.data)
      newsStore.resetLimit()
      updateVisibleNews()
      if ((window.innerHeight + window.scrollY) >= document.body.offsetHeight - 2) {
        loadMore()
      }
    }
  } catch (error) {
    // Ignore error, already handled in 注册
  }
}

const resetForms = () => {
  signInIdentifier.value = ''
  signInPassword.value = ''
  signUpEmail.value = ''
  signUpPassword.value = ''
  signUpPasswordConfirm.value = ''
  signUpUserGroup.value = 'normal_user'
}

const loadMore = async () => {
  if (loading.value || newsStore.reachedLimit) return;
  
  loading.value = true;
  try {
    // Fetch more news from API
    const result = await newsStore.fetchNews();
    updateVisibleNews();
    
    // If we've reached the limit, show message
    if (result.reachedLimit) {
      console.log('Reached news limit');
    }
  } catch (error) {
    console.error('Error loading more news:', error);
  } finally {
    loading.value = false;
  }
};

const updateVisibleNews = () => {
  visibleNews.value = [...newsStore.newsList];
};

const handleScroll = () => {
  // Improved scroll detection for bottom of page
  const scrollTop = window.pageYOffset || document.documentElement.scrollTop;
  const windowHeight = window.innerHeight;
  const documentHeight = document.documentElement.scrollHeight;
  
  // Trigger load more when user hits the bottom of the page
  if (scrollTop + windowHeight >= documentHeight) {
    if (!loading.value && !newsStore.reachedLimit) {
      console.log('Reached bottom of page, loading more news...');
      loadMore();
    }
  }
};

const handleSearchSubmit = (searchData) => {
  console.log('Search submitted:', searchData);
  // The validation is already handled in SearchBar component
  // This function can be used for any additional processing if needed
};

onMounted(async () => {
  if (newsStore.newsList.length === 0) {
    await newsStore.fetchNews();
  }
  updateVisibleNews();
  window.addEventListener('scroll', handleScroll);
});

onUnmounted(() => {
  window.removeEventListener('scroll', handleScroll);
});
</script>

<style scoped>
.home-body-parallax {
  position: relative;
  background-image: url('/src/images/home-parallax/homepage_parallax.jpg');
  background-attachment: fixed;
  background-position: center;
  background-repeat: no-repeat;
  background-size: cover;
  padding: 6rem 0;
}

.home-body-parallax::before {
  content: '';
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background-color: rgba(255, 255, 255, 0.2);
  z-index: 1;
}

.home-body-parallax h1,
.home-body-parallax p {
  position: relative;
  z-index: 2;
}

.home-body-parallax-content{
  background-color: rgba(255, 255, 255, 0.2);
  padding-top: 15px;
  padding-bottom: 15px;
}



</style>
