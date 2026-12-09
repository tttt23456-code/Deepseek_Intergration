<template>
  <div class="min-h-screen bg-neutral-50">
    <!-- Header -->
    <header class="bg-white border-b border-neutral-200 sticky top-0 z-50">
      <div class="container">
        <div class="flex items-center h-20 justify-around">
          <div class="flex items-center space-x-12">
            <div class="flex-shrink-0">
              <!--<router-link to="/" class="flex items-center">
                <img src="/src/images/logo/Carbon_AI_Logo.png" alt="Carbon AI Logo" class="w-[110px] h-auto" />
              </router-link>-->
            </div>
            <nav class="hidden md:flex space-x-2 navbar">
              <router-link 
                v-for="item in navigationItems" 
                :key="item.path"
                :to="item.path" 
                class="px-6 py-3 rounded-lg text-secondary hover:text-primary hover:bg-neutral-50 text-base font-medium transition-colors duration-200"
                :class="{ 'text-primary bg-neutral-50': $route.path === item.path }"
              >
                {{ item.name }}
              </router-link>
            </nav>
          </div>
          <div class="flex items-center space-x-4">
            <AuthButtons />
            <button class="md:hidden p-2 rounded-lg hover:bg-neutral-100" @click="toggleMobileMenu">
              <svg class="w-6 h-6 text-secondary" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path v-if="!isMobileMenuOpen" stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 6h16M4 12h16M4 18h16" />
                <path v-else stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" />
              </svg>
            </button>
          </div>
        </div>
        
        <!-- Mobile Navigation -->
        <div v-show="isMobileMenuOpen" class="md:hidden py-4 border-t border-neutral-200">
          <div class="space-y-1">
            <router-link 
              v-for="item in navigationItems" 
              :key="item.path"
              :to="item.path" 
              class="block px-6 py-3 rounded-lg text-secondary hover:text-primary hover:bg-neutral-50 text-base font-medium transition-colors duration-200"
              :class="{ 'text-primary bg-neutral-50': $route.path === item.path }"
              @click="isMobileMenuOpen = false"
            >
              {{ item.name }}
            </router-link>
          </div>
        </div>
      </div>
    </header>
    <img
      src="/public/images/bg1x.png"
      srcset="
        /public/images/bg1x.png 1x,
        /public/images/bg2x.png 2x,
        /public/images/bg3x.png 3x,
        /public/images/bg4x.png 4x
      "
      alt="Background"
      class="absolute w-full h-full z-0"
    />

    <!-- Main Content -->
    <main class="relative z-10 min-h-[calc(100vh-5rem)]">
      <slot></slot>
    </main>

  </div>
</template>

<script setup>
import { ref } from 'vue'
import { useRoute } from 'vue-router'
import AuthButtons from '../Auth/AuthButtons.vue'

const route = useRoute()
const isMobileMenuOpen = ref(false)

const navigationItems = [
  { name: '主页', path: '/' },
  { name: '新闻', path: '/news' },
  { name: '数据库', path: '/database' },
  { name: '计算器', path: '/calculator' },
  { name: '知识库问答', path: '/rag' },
  //{ name: '联系', path: '/contact' }
]

const toggleMobileMenu = () => {
  isMobileMenuOpen.value = !isMobileMenuOpen.value
}
</script>

<style scoped>
.wave {
  position: absolute;
  width: 200%;
  height: 100%;
  bottom: 0;
  background: #257c1d;
  border-radius: 50%;
  opacity: 0.6;
  animation: wave 8s ease-in-out infinite;
  transform-origin: center bottom;
}

@keyframes wave {
  0% {
    transform: translateX(-50%) translateZ(0) scaleY(0.5);
  }
  25% {
    transform: translateX(-25%) translateZ(0) scaleY(0.8);
  }
  50% {
    transform: translateX(0%) translateZ(0) scaleY(0.5);
  }
  75% {
    transform: translateX(25%) translateZ(0) scaleY(0.8);
  }
  100% {
    transform: translateX(50%) translateZ(0) scaleY(0.5);
  }
}

.navbar a{
  font-family: "Alibaba PuHuiTi";
  font-weight: 300;
  font-size: 18px;
}
</style> 