<template>
  <div class="min-h-screen bg-slate-50">
    <header class="fixed w-[100%] top-20 z-30 backdrop-blur supports-[backdrop-filter]:bg-white/70 bg-white/90 border-b border-slate-200/80">
      <div class="mx-auto max-w-7xl px-4 py-3 flex items-center gap-3">
        <!-- 返回（浅描边 + 轻悬停） -->
        <button @click="goBack" class="inline-flex items-center gap-2 rounded-lg px-3 py-2 border border-slate-300 hover:bg-slate-50 text-slate-700 transition">
          <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15 19l-7-7 7-7" />
          </svg>
          <span class="text-sm font-medium">返回</span>
        </button>

        <!-- 面包屑（低对比度） -->
        <nav class="ml-1 hidden md:flex items-center text-sm text-slate-500">
          <span class="hover:text-slate-700 cursor-default">新闻</span>
          <span class="px-2">/</span>
          <span class="text-slate-900 line-clamp-1">{{ newsTitle || '详情' }}</span>
        </nav>

        <!-- 右侧操作（一个描边，一个主按钮） -->
        <div class="ml-auto flex items-center gap-2">
          <button class="rounded-lg px-3 py-2 text-sm font-medium border border-slate-300 hover:bg-slate-50 text-slate-700">分享</button>
          <button class="rounded-lg px-3 py-2 text-sm font-semibold bg-[#0B66C3] text-white hover:brightness-95 shadow-sm">保存</button>
        </div>
      </div>
    </header>

    <!-- 页面主体 -->
    <div class="mx-auto max-w-7xl px-4 py-10 relative z-10 mt-[80px]">
      <div class="grid grid-cols-1 lg:grid-cols-[1fr_320px] gap-8">
        <!-- 主内容 -->
        <section class="space-y-6">
          <!-- 标题卡片（白底薄边、圆角适中、标题更粗） -->
          <div class="bg-white rounded-xl border border-slate-200 shadow-sm">
            <div class="p-7 lg:p-9">
              <h1 class="text-3xl lg:text-4xl font-bold tracking-tight text-slate-900">{{ newsTitle }}</h1>

              <!-- 元信息行：域名 / 发布时间（白底胶囊 + 细边） -->
              <div class="mt-4 flex flex-wrap items-center gap-2 text-sm">
                <template v-if="firstDomain">
                  <span class="inline-flex items-center gap-2 rounded-full bg-white text-slate-700 px-3 py-1 border border-slate-300 ring-1 ring-slate-200/60">
                    <span class="i-carbon-link text-base"></span>
                    {{ firstDomain }}
                  </span>
                </template>
                <template v-if="newsPublishTime">
                  <span class="inline-flex items-center gap-2 rounded-full bg-white text-slate-700 px-3 py-1 border border-slate-300 ring-1 ring-slate-200/60">
                    <span class="i-carbon-time text-base"></span>
                    {{ formattedPublishTime }}
                  </span>
                </template>
              </div>
            </div>

            <div class="h-px bg-slate-100"></div>

            <!-- 摘要（更大的行高 + 展开按钮为品牌蓝） -->
            <div class="p-7 lg:p-9">
              <p :class="['leading-8 text-slate-800 whitespace-pre-line', expanded ? '' : 'line-clamp-6']">{{ newsSummary }}</p>
              <div v-if="shouldShowToggle" class="mt-3">
                <button @click="expanded = !expanded" class="text-sm font-semibold text-[#0B66C3] hover:underline">
                  {{ expanded ? '收起' : '展开更多' }}
                </button>
              </div>
            </div>
          </div>

          <!-- 来源链接列表（行内轻悬停高亮） -->
          <div v-if="sourceLinks.length" class="bg-white rounded-xl border border-slate-200 shadow-sm">
            <div class="p-7 lg:p-9">
              <h2 class="text-lg font-semibold text-slate-900 mb-4">来源链接</h2>
              <ul class="divide-y divide-slate-100">
                <li v-for="(link, idx) in sourceLinks" :key="idx" class="py-3">
                  <a :href="link" target="_blank" class="group flex items-center gap-3 rounded-lg px-2 -mx-2 hover:bg-slate-50 transition">
                    <div class="size-8 rounded-lg bg-white flex items-center justify-center border border-slate-300 ring-1 ring-slate-200/60">
                      <span class="i-carbon-launch text-base text-slate-700"></span>
                    </div>
                    <div class="min-w-0">
                      <div class="text-slate-900 group-hover:underline truncate">{{ link }}</div>
                      <div class="text-xs text-slate-500 truncate">{{ getDomain(link) }}</div>
                    </div>
                    <svg class="w-4 h-4 ml-auto text-slate-400 group-hover:text-slate-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M17 7h-6m6 0v6m0-6L7 17" />
                    </svg>
                  </a>
                </li>
              </ul>
            </div>
          </div>

          <!-- 调试信息（可选） -->
          <details class="bg-white rounded-xl border border-slate-200 p-5 text-sm text-slate-600" v-if="showDebug">
            <summary class="cursor-pointer select-none text-slate-900 font-medium">调试信息</summary>
            <div class="mt-2 space-y-2">
              <div>history.state: <code class="break-all">{{ historyStateDebug }}</code></div>
              <div>sessionStorage: <code class="break-all">{{ sessionStorageDebug }}</code></div>
            </div>
          </details>
        </section>

        <!-- 侧边栏（卡片留白更大、描边更淡） -->
        <aside class="space-y-6">
          

          <div class="bg-white rounded-xl border border-slate-200 shadow-sm p-6">
            <h3 class="text-sm font-semibold text-slate-900 mb-3">关键信息</h3>
            <dl class="grid grid-cols-1 gap-3 text-sm">
              <div class="flex items-start gap-3">
                <dt class="text-slate-500 w-24 shrink-0">发布时间</dt>
                <dd class="text-slate-900">{{ formattedPublishTime || '—' }}</dd>
              </div>
              <div class="flex items-start gap-3">
                <dt class="text-slate-500 w-24 shrink-0">主来源</dt>
                <dd class="text-slate-900">{{ firstDomain || '—' }}</dd>
              </div>
              <div class="flex items-start gap-3" v-if="sourceLinks.length > 1">
                <dt class="text-slate-500 w-24 shrink-0">更多来源</dt>
                <dd class="text-slate-900">{{ sourceLinks.length - 1 }} 个</dd>
              </div>
            </dl>
          </div>

          <div class="bg-white rounded-xl border border-slate-200 shadow-sm p-4 flex flex-col gap-2">
            <button class="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50">复制标题</button>
            <button class="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50">复制摘要</button>
            <button class="w-full rounded-lg bg-[#0B66C3] text-white px-3 py-2 text-sm font-semibold hover:brightness-95 shadow-sm">导出</button>
          </div>
        </aside>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useSearchStore } from '../composables/useSearchStore'

const route = useRoute()
const router = useRouter()
const searchStore = useSearchStore()

const newsTitle = ref('')
const newsSummary = ref('')
const newsContent = ref('')
const newsSource = ref('')
const newsPublishTime = ref('')

// UI 状态
const expanded = ref(false)
const showDebug = ref(false)

// 调试信息
const historyStateDebug = ref('')
const sessionStorageDebug = ref('')

// 解析来源链接
const sourceLinks = computed(() => {
  if (!newsSource.value) return []
  return newsSource.value.split(',').map(s => s.trim()).filter(Boolean)
})

// 主域名
const getDomain = (url) => {
  try {
    const { hostname } = new URL(url)
    return hostname.replace(/^www\./, '')
  } catch { return '' }
}
const firstDomain = computed(() => sourceLinks.value.length ? getDomain(sourceLinks.value[0]) : '')

// 时间格式化
const formattedPublishTime = computed(() => formatDate(newsPublishTime.value))
function formatDate(input) {
  if (!input) return ''
  try {
    const d = new Date(input)
    if (isNaN(d.getTime())) return String(input)
    const y = d.getFullYear()
    const m = String(d.getMonth() + 1).padStart(2, '0')
    const day = String(d.getDate()).padStart(2, '0')
    return `${y}-${m}-${day}`
  } catch {
    return String(input)
  }
}

// 摘要展开按钮是否显示
const shouldShowToggle = computed(() => (newsSummary.value || '').length > 200)

// 返回逻辑
const goBack = () => {
  const isSearchResult = route.state && route.state.isSearchResult
  if (isSearchResult && searchStore.result) {
    router.push({ name: 'news' })
  } else {
    router.go(-1)
  }
}

onMounted(() => {
  // 滚动到页面顶部
  window.scrollTo({ top: 0, left: 0, behavior: 'smooth' })
  
  // 读取 history.state
  try {
    const historyState = window.history.state
    historyStateDebug.value = JSON.stringify(historyState)
  } catch (e) {
    historyStateDebug.value = 'Error accessing history state'
  }

  // 读取 sessionStorage
  try {
    const storedData = sessionStorage.getItem('newsDetailData')
    sessionStorageDebug.value = storedData || 'No data in sessionStorage'
  } catch (e) {
    sessionStorageDebug.value = 'Error accessing sessionStorage'
  }

  let newsData = null

  if (route.state && route.state.news) {
    newsData = route.state.news
  } else {
    try {
      const historyState = window.history.state
      if (historyState && historyState.news) {
        newsData = historyState.news
      }
    } catch (e) { /* noop */ }
  }

  if (!newsData) {
    try {
      const storedData = sessionStorage.getItem('newsDetailData')
      if (storedData) newsData = JSON.parse(storedData)
    } catch (e) { /* noop */ }
  }

  if (newsData) {
    newsTitle.value = newsData.title || ''
    newsSummary.value = newsData.summary || ''
    newsContent.value = newsData.content || ''
    newsSource.value = newsData.source || ''
    newsPublishTime.value = newsData.publish_time || ''
  } else {
    const decodedTitle = decodeURIComponent(route.params.title || '')
    newsTitle.value = decodedTitle
  }
})
</script>

<style scoped>
/* 简单图标占位（如未装 icon 库） */
.i-carbon-link::before { content: '🔗'; display: inline-block; transform: translateY(1px); }
.i-carbon-time::before { content: '⏱️'; display: inline-block; transform: translateY(1px); }
.i-carbon-launch::before { content: '↗'; display: inline-block; transform: translateY(1px); }

/* 兼容：无 line-clamp 插件时的降级 */
.line-clamp-6 { display: -webkit-box; -webkit-line-clamp: 6; -webkit-box-orient: vertical; overflow: hidden; }
</style>