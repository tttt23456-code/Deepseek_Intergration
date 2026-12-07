<template>
  <div class="container mx-auto px-4 w-[900px] pb-20">
    <h1 class="z-10 relative text-center mt-[120px]">新闻资讯</h1>

    <SearchBar :rag="true" :sql="false" :showButtons="false" @submit_search="handleSearchSubmit" />
    <div v-if="loading" class="flex flex-col items-center justify-center py-16">
      <div class="relative">
          <div class="h-16 w-16 rounded-full border-4 border-slate-200 border-t-[#0B66C3] animate-spin"></div>
          <span class="absolute inset-0 flex items-center justify-center text-[#0B66C3] font-semibold">⏳</span>
      </div>
      <p class="mt-4 text-slate-600 text-sm animate-pulse">加载中，请稍候…</p>
    </div>
    <template v-else>
      <div v-if="searchStore.result && searchStore.result.error" class="text-red-500 mt-2">
        {{ searchStore.result.error }}
      </div>
      <div v-if="searchStore.result && (searchStore.result.code === 200 || searchStore.result.code === '200') && searchStore.result.data && searchStore.result.data.reference_list" class="z-10 relative">
        <div class="mt-4 container mx-auto px-4 z-10 relative w-[900px]">
          <div v-if="searchStore.result.data.agent_message" class="whitespace-pre-wrap text-sm rounded-md border border-blue-200 bg-blue-50 text-blue-800 px-4 py-3">
            <p>根据您的问题返回的答案：</p>
            <p>{{ searchStore.result.data.agent_message }}</p>
          </div>
          <div v-for="(news, idx) in searchStore.result.data.reference_list" :key="idx" class="mt-5">
            <NewsBlock :news="news" :isSearchResult="true" />
          </div>
        </div>
      </div>
      <div v-else>
        <div v-for="(news, idx) in visibleNews" class="mt-5 z-10 relative" :key="idx">
          <NewsBlock :news="news" :isSearchResult="false" />
        </div>
      </div>
      <div v-if="newsStore.reachedLimit && visibleNews.length > 0 && !searchStore.result"
           class="fixed left-0 bottom-0 w-full z-50 flex flex-col items-center justify-center"
           style="pointer-events: none;">
        <div class="w-full bg-black bg-opacity-80 text-white text-center py-4 flex flex-col items-center"
             style="pointer-events: auto;">
          <template v-if="!isLogin">
            <div class="mb-2">请登录或者注册来获得更多资讯</div>
            <div class="flex gap-4">
              <button class="px-4 py-2 rounded bg-white bg-opacity-90 text-black font-semibold hover:bg-opacity-100 transition" @click="openModal('signup')">注册</button>
              <button class="px-4 py-2 rounded bg-white bg-opacity-90 text-black font-semibold hover:bg-opacity-100 transition" @click="openModal('signin')">登录</button>
            </div>
          </template>
          <template v-else>
            <div>没有更多数据...</div>
          </template>
        </div>
      </div>
      <!-- Auth Modal (unchanged) -->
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
                placeholder="请输入密码"
              />
            </div>
            <div>
              <label class="block text-sm font-medium text-secondary mb-1">确认密码</label>
              <input
                v-model="signUpPasswordConfirm"
                type="password"
                required
                class="w-full px-4 py-2 rounded-lg border border-neutral-300 focus:border-primary focus:ring-2 focus:ring-primary/20 outline-none transition-all duration-200"
                placeholder="请确认密码"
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
    </template>
  </div>
</template>

<script setup>
import { ref, onMounted, onUnmounted } from "vue";
import { useNewsStore } from '../composables/useNewsStore';
import NewsBlock from '../components/NewsBlock.vue';
import SearchBar from '../components/SearchBar.vue';
import { useSearchStore } from '../composables/useSearchStore';
import { useLoginState } from '../composables/useLoginState';
import { useAuthToken } from '../composables/useAuthToken';
import axios from 'axios';

const newsStore = useNewsStore();
const searchStore = useSearchStore();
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
      alert(error.response?.data?.message || '登录错误')
    }
    console.error('登录错误:', error)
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
  // Only handle scroll for news list, not search results
  if (searchStore.result) return;
  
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
  // Set the searchStore params directly
  searchStore.setParams({
    question: searchData.text,
    rag: true,
    sql: false
  });
  // Trigger the fetch
  fetchSearchResult();
};


//update the axios here
const fetchSearchResult = async () => {
  loading.value = true;
  try {
    const res = await axios.post('/api/chat_func', searchStore.params);
    // If code is 200 and reference_list exists, set news array
    if (
      (res.data.code === 200 || res.data.code === "200") &&
      res.data.data &&
      res.data.data.reference_list
    ) {
      searchStore.setResult(res.data); // Save to Pinia store
      visibleNews.value = res.data.data.reference_list;
    } else {
      visibleNews.value = [];
    }
  } catch (e) {
    console.error('Error fetching search result:', e);
    visibleNews.value = [];
  } finally {
    loading.value = false;
  }
};

onMounted(async () => {
  // If there is already a search result, use it
  if (searchStore.result) {
    if (searchStore.result.data && searchStore.result.data.reference_list) {
      visibleNews.value = searchStore.result.data.reference_list;
    }
  } else if (searchStore.params) {
    // If there are search params but no result, fetch the search
    fetchSearchResult();
  } else {
    // Load regular news if no search context
    if (newsStore.newsList.length === 0) {
      await newsStore.fetchNews();
      updateVisibleNews();
    } else {
      updateVisibleNews();
    }
  }
  
  window.addEventListener('scroll', handleScroll);
});

onUnmounted(() => {
  window.removeEventListener('scroll', handleScroll);
});
</script> 