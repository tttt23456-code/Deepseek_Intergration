import { createApp } from 'vue'
import { createRouter, createWebHistory } from 'vue-router'
import { createPinia } from 'pinia'
import './fonts.css'
import './style.css'
import App from './App.vue'
import { setupAxiosInterceptor } from './composables/useAxiosInterceptor'

// Import pages
import Home from './pages/Home.vue'
import News from './pages/News.vue'
import Contact from './pages/Contact.vue'
import Database from './pages/Database.vue'
import NewsDetail from './pages/NewsDetail.vue'
import CalculatorStatic from './pages/CalculatorStatic.vue'
import RagChat from './pages/RagChat.vue'

// Create router
const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', component: Home },
    { path: '/news', component: News },
    { path: '/database', component: Database },
    { path: '/contact', component: Contact },
    { path: '/rag', component: RagChat, meta: { title: '知识库问答' } },
    { path: '/calculator', component: CalculatorStatic, meta: { title: '计算器' } },
    {
      path: '/news-detail/:title',
      name: 'news_detail',
      component: NewsDetail   
    }
  ]
})

// Setup axios interceptor for authentication
setupAxiosInterceptor()

const app = createApp(App)
const pinia = createPinia()
app.use(pinia)
app.use(router)
app.mount('#app') 