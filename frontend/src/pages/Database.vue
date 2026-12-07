<template>
  <div>
    <div class="container mx-auto px-4 w-[900px]">
      <h1 class="z-10 relative text-center mt-[120px]">数据库</h1>
      <SearchBar :rag="false" :sql="true" :showButtons="false" @submit_search="handleSearchSubmit" />
    </div>

    <div v-if="agentMessage" class="mt-4 container mx-auto px-4 z-10 relative w-[900px]">
      <div class="whitespace-pre-wrap text-sm rounded-md border border-blue-200 bg-blue-50 text-blue-800 px-4 py-3">
        {{ agentMessage }}
      </div>
    </div>

    <div class="mx-auto px-4 py-8 z-10 relative">
      <div class="flex justify-between items-center mb-6 w-[90vw]">
        <h1 class="text-3xl font-bold text-gray-900">数据库</h1>
      </div>

      <div>
        <div class="flex space-x-4 mb-4 w-[90vw] flex-wrap flex-row">
          <button
            v-for="tab in tabs"
            :key="tab"
            @click="selectedTab = tab"
            class="mb-[10px]"
            :class="['px-4 py-2 rounded-t', selectedTab === tab ? 'bg-blue-500 text-white active-color-btn' : 'bg-gray-200 text-gray-700 golden-btn']"
          >
            {{ tab }}
          </button>
        </div>
        <div>
          <button
            @click="showOverview = true"
            class="px-4 py-2 rounded-t bg-gray-100 text-blue-700 border border-blue-300 ml-2"
          >
            概览筛选
          </button>
        </div>

        <!-- 错误显示 -->
        <div v-if="searchResult && (searchResult.code === 500 || searchResult.code === '500')">
          <div class="my-4 p-4 bg-red-50 rounded border border-red-200">
            <div class="text-red-500">
              <strong>错误：</strong> {{ searchResult.message }}
            </div>
          </div>
        </div>

        <div
          v-if="selectedTab && tableData[selectedTab] && tableInfo[selectedTab] && tableInfo[selectedTab].fields"
          class="relative z-10"
        >
          <!-- 工具行 -->
          <div class="flex items-center justify-between mb-3">
            <div class="text-sm text-neutral-500">
              {{ (tableData[selectedTab] || []).length }} 条记录 ·
              {{ Object.keys(tableInfo[selectedTab].fields).length }} 列
            </div>
            <div class="flex items-center gap-2">
              <button
                class="px-2.5 py-1.5 text-xs rounded border border-neutral-200 hover:bg-neutral-50"
                @click="rowDense = rowDense === 'normal' ? 'compact' : 'normal'"
              >
                行距：{{ rowDense === 'normal' ? '正常' : '紧凑' }}
              </button>
            </div>
          </div>

          <!-- 横向可拖拽滚动容器 -->
          <div
            ref="hScrollWrap"
            class="relative overflow-x-auto rounded-xl border border-neutral-200 shadow-sm crunch-scroll"
            @mousedown="onDragStart"
            @mousemove="onDragMove"
            @mouseleave="onDragEnd"
            @mouseup="onDragEnd"
          >
            <!-- 右侧渐变提示可滚动 -->
            <div class="pointer-events-none absolute right-0 top-0 h-full w-10 bg-gradient-to-l from-white to-transparent"></div>

            <table class="min-w-full table-fixed">
              <thead class="sticky top-0 z-20 bg-white/95 backdrop-blur border-b border-neutral-200">
                <tr>
                  <th
                    v-for="col in colKeys"
                    :key="col"
                    class="group px-4 py-3 text-left text-[11px] font-semibold uppercase tracking-wide text-neutral-500 select-none whitespace-nowrap"
                    :style="thStyle"
                    @click="sortBy(col)"
                  >
                    <div class="flex items-center gap-1.5">
                      <span class="truncate" :title="prettyCol(col)">{{ prettyCol(col) }}</span>
                      <span v-if="sortColumn === col" class="text-neutral-400">
                        {{ sortOrder === 'asc' ? '▲' : '▼' }}
                      </span>
                      <span v-else class="opacity-0 group-hover:opacity-100 text-neutral-300">⇅</span>
                    </div>
                  </th>
                </tr>
              </thead>

              <tbody :class="['divide-y divide-neutral-100 bg-white', rowDense === 'compact' ? 'text-[13px]' : 'text-sm']">
                <tr
                  v-for="(row, idx) in visibleRows"
                  :key="idx"
                  class="hover:bg-neutral-50/80 transition-colors"
                  :class="idx % 2 === 1 ? 'bg-neutral-200' : ''"
                >
                  <td
                    v-for="col in colKeys"
                    :key="col + '_' + idx"
                    class="align-top px-4"
                    :class="rowDense === 'compact' ? 'py-1.5' : 'py-2.5'"
                    :style="tdStyle"
                  >
                    <div class="flex items-start gap-2">
                      <div class="min-w-0 flex-1">
                        <component
                          :is="getCellComponent(row[col])"
                          :value="row[col]"
                          :title="String(row[col] ?? '')"
                        />
                      </div>
                      <button
                        v-if="isUrl(row[col])"
                        class="shrink-0 self-start px-1.5 py-0.5 text-[11px] border border-neutral-200 rounded hover:bg-neutral-50"
                        @click="copyToClipboard(String(row[col]))"
                        title="复制链接"
                      >
                        复制
                      </button>
                    </div>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>

          <!-- 未登录黑条 -->
          <div v-if="!isLogin && (tableData[selectedTab] && tableData[selectedTab].length > 0)" class="fixed left-0 bottom-0 w-full z-50 flex flex-col items-center justify-center" style="pointer-events: none;">
            <div class="w-full bg-black bg-opacity-80 text-white text-center py-4 flex flex-col items-center" style="pointer-events: auto;">
              <div class="mb-2">请注册或登录以查看更多记录</div>
              <div class="flex gap-4">
                <button class="px-4 py-2 rounded bg-white bg-opacity-90 text-black font-semibold hover:bg-opacity-100 transition" @click="openModal('signup')">注册</button>
                <button class="px-4 py-2 rounded bg-white bg-opacity-90 text-black font-semibold hover:bg-opacity-100 transition" @click="openModal('signin')">登录</button>
              </div>
            </div>
          </div>
        </div>

        <!-- 概览筛选弹窗 -->
        <div v-if="showOverview" class="fixed inset-0 bg-black bg-opacity-30 flex items-start justify-center z-50">
          <div class="bg-white rounded-lg shadow-lg p-0 w-full max-w-xl relative mt-28 mb-32 max-h-[80vh] flex flex-col">
            <button @click="showOverview = false" class="absolute top-2 right-2 text-gray-400 hover:text-gray-700 z-20">&times;</button>
            <div class="sticky top-0 bg-white z-10 px-6 pt-6 pb-2 border-b">
              <h2 class="text-xl font-bold">概览筛选</h2>
            </div>
            <form @submit.prevent class="flex-1 overflow-y-auto px-6 py-4">
              <div v-for="(type, col) in tableInfo[selectedTab]?.fields || {}" :key="col" class="mb-4">
                <label class="block text-gray-700 mb-1">{{ col.replace(/_/g, ' ') }}</label>
                <template v-if="type && type.toLowerCase().includes('varchar')">
                  <input v-model="filters[col]" type="text" class="border rounded px-2 py-1 w-full" placeholder="请输入搜索文本..." />
                </template>
                <template v-else-if="type && (type.toLowerCase().includes('date') || type.toLowerCase().includes('time'))">
                  <div class="flex space-x-2">
                    <input v-model="filters[col + '_start']" type="date" class="border rounded px-2 py-1 w-1/2" placeholder="开始日期" />
                    <input v-model="filters[col + '_end']" type="date" class="border rounded px-2 py-1 w-1/2" placeholder="结束日期" />
                  </div>
                </template>
                <template v-else-if="type && (type.toLowerCase().includes('int') || type.toLowerCase().includes('float') || type.toLowerCase().includes('double') || type.toLowerCase().includes('number') || type.toLowerCase().includes('decimal'))">
                  <div class="flex space-x-2">
                    <input v-model.number="filters[col + '_min']" type="number" class="border rounded px-2 py-1 w-1/2" placeholder="最小值" />
                    <input v-model.number="filters[col + '_max']" type="number" class="border rounded px-2 py-1 w-1/2" placeholder="最大值" />
                  </div>
                </template>
                <template v-else>
                  <input v-model="filters[col]" type="text" class="border rounded px-2 py-1 w-full" placeholder="请输入值..." />
                </template>
              </div>
              <div class="h-16"></div>
            </form>
            <div class="sticky bottom-0 bg-white z-10 px-6 pb-6 pt-2 border-t flex justify-end space-x-2">
              <button type="button" @click="resetFilters" :disabled="isLoading" class="px-4 py-2 bg-gray-200 rounded disabled:opacity-50">
                {{ isLoading ? '重置中...' : '重置' }}
              </button>
              <button type="button" @click="clearFilters" class="px-4 py-2 bg-gray-300 rounded">清空</button>
              <button type="button" @click="applyFilters" :disabled="isLoading" class="px-4 py-2 bg-blue-500 text-white rounded disabled:opacity-50">
                {{ isLoading ? '应用中...' : '应用' }}
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- 登录/注册弹窗 -->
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

        <!-- 登录 -->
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
          <button type="submit" class="btn color-btn w-full">登录</button>
          <p class="text-center text-sm text-neutral-600">
            还没有账户？
            <button type="button" @click="activeForm = 'signup'" class="text-primary hover:text-primary-dark font-medium transition-colors duration-200">
              注册
            </button>
          </p>
        </form>

        <!-- 注册 -->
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
          <button type="submit" class="btn-primary w-full">注册</button>
          <p class="text-center text-sm text-neutral-600">
            已经有账户？
            <button type="button" @click="activeForm = 'signin'" class="text-primary hover:text-primary-dark font-medium transition-colors duration-200">
              登录
            </button>
          </p>
        </form>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted, watch, h } from 'vue'
import { useSearchStore } from '../composables/useSearchStore'
import axios from 'axios'
import { useLoginState } from '../composables/useLoginState'
import { useAuthToken } from '../composables/useAuthToken'
import SearchBar from '../components/SearchBar.vue'

// ========= 原有状态 =========
const selectedTable = ref('')
const formData = ref({})
const filteredData = ref([])
const searchStore = useSearchStore()
const searchResult = ref(null)
const showOverview = ref(false)
const selectedTab = ref('')
const tabs = ref([])
const filters = reactive({})
const tableData = reactive({})
const colsType = reactive({})
const sortColumn = ref('')
const sortOrder = ref('asc')
const tableInfo = reactive({})
const isLoading = ref(false)
const { isLogin, currentUser } = useLoginState()
const { setToken, getToken } = useAuthToken()
const showAuthModal = ref(false)
const authMode = ref('signin')
const showModal = ref(false)
const activeForm = ref('signin')

const rowDense = ref('normal') // 'normal' | 'compact'
const hScrollWrap = ref(null)

const agentMessage = ref('')

// 列 keys
const colKeys = computed(() => Object.keys(tableInfo[selectedTab.value]?.fields || {}))

// 列宽策略：支持很多列
const thStyle = computed(() => ({
  minWidth: '160px',
  width: `${Math.max(160, 1000 / Math.max(colKeys.value.length, 1))}px`,
}))
const tdStyle = thStyle

// 列标题美化
const prettyCol = (k) => k.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase())

// URL 识别
const isUrl = (v) => {
  if (v == null) return false
  const s = String(v).trim()
  return /^(https?:\/\/|www\.)[^\s]+$/i.test(s)
}

// 复制 URL
const copyToClipboard = async (text) => {
  try { await navigator.clipboard.writeText(text) } catch (e) { console.warn('复制失败', e) }
}

// 横向拖拽滚动
let isDragging = false
let startX = 0
let scrollLeft = 0
const onDragStart = (e) => {
  const el = hScrollWrap.value
  if (!el) return
  isDragging = true
  startX = e.pageX - el.offsetLeft
  scrollLeft = el.scrollLeft
  el.classList.add('dragging')
}
const onDragMove = (e) => {
  if (!isDragging) return
  const el = hScrollWrap.value
  const x = e.pageX - el.offsetLeft
  const walk = (x - startX) * 1
  el.scrollLeft = scrollLeft - walk
}
const onDragEnd = () => {
  isDragging = false
  const el = hScrollWrap.value
  el && el.classList.remove('dragging')
}

// 单元格渲染组件选择
const getCellComponent = (val) => {
  if (Array.isArray(val)) return CellArray
  if (val && typeof val === 'object') return CellObject
  if (isUrl(val)) return CellUrl
  return CellText
}

// ========= 原有方法 =========
function openModal(type) {
  activeForm.value = type
  showModal.value = true
}

// Helper function to determine input type based on field type（保留）
const getInputType = (fieldType) => {
  const type = fieldType.toLowerCase()
  if (type.includes('varchar') || type.includes('text') || type.includes('char')) return 'text'
  else if (type.includes('date') || type.includes('time')) return 'date'
  else if (type.includes('int') || type.includes('float') || type.includes('double') || type.includes('number') || type.includes('decimal')) return 'number'
  else return 'text'
}

const updateSelectedTable = (value) => { selectedTable.value = value }
const updateFormData = (value) => { formData.value = value }
const updateFilteredData = (value) => { filteredData.value = value }

const fetchTableInfo = async () => {
  try {
    const token = getToken();
    const axiosConfig = token ? { headers: { 'Authorization': `Token ${token}` } } : {};
    const res = await axios.post('/api/get_sql_data', {
      sql_task: 'fetch_table_info',
      sql_table_name: '',
      sql_conditions: {}
    }, axiosConfig)

    if (res.data && Array.isArray(res.data.data)) {
      tabs.value = res.data.data.map(tbl => tbl.table_name)
      res.data.data.forEach(tbl => {
        tableInfo[tbl.table_name] = { fields: tbl.table_info }
      })
      if (tabs.value.length > 0) {
        selectedTab.value = tabs.value[0]
        fetchTableData(tabs.value[0])
      }
    }
  } catch (e) {
    console.error('Failed to fetch table info:', e)
  }
}

const fetchTableData = async (tableName, conditions = {}) => {
  if (!tableName) return
  try {
    const token = getToken();
    const axiosConfig = token ? { headers: { 'Authorization': `Token ${token}` } } : {};
    const res = await axios.post('/api/get_sql_data', {
      sql_task: 'fetch_sql_data',
      sql_table_name: tableName,
      sql_conditions: conditions
    }, axiosConfig)
    tableData[tableName] = res.data.data
  } catch (e) {
    console.error('Failed to fetch table data:', e)
  }
}

onMounted(async () => {
  if (searchStore.params && searchStore.params.question && searchStore.params.sql == true) {
    await fetchSearchResult()
  } else {
    await fetchTableInfo()
  }
})

watch(selectedTab, (newTab) => { if (newTab) fetchTableData(newTab) })

const clearFilters = () => {
  for (const key in filters) { if (filters[key] !== undefined) filters[key] = '' }
}

const resetFilters = async () => {
  isLoading.value = true
  try {
    for (const key in filters) { if (filters[key] !== undefined) filters[key] = '' }
    await fetchTableData(selectedTab.value, {})
    showOverview.value = false
  } catch (e) {
    console.error('Failed to reset filters:', e)
  } finally {
    isLoading.value = false
  }
}

const sortBy = (col) => {
  if (sortColumn.value === col) sortOrder.value = sortOrder.value === 'asc' ? 'desc' : 'asc'
  else { sortColumn.value = col; sortOrder.value = 'asc' }
}

const filteredRows = computed(() => {
  let rows = tableData[selectedTab.value] || []
  if (sortColumn.value) {
    rows = [...rows].sort((a, b) => {
      const aVal = a[sortColumn.value]
      const bVal = b[sortColumn.value]
      if (aVal == null) return 1
      if (bVal == null) return -1
      if (typeof aVal === 'number' && typeof bVal === 'number') {
        return sortOrder.value === 'asc' ? aVal - bVal : bVal - aVal
      }
      return sortOrder.value === 'asc'
        ? String(aVal).localeCompare(String(bVal))
        : String(bVal).localeCompare(String(aVal))
    })
  }
  return rows
})

// 非登录用户限制可见记录
const visibleRows = computed(() => {
  const rows = filteredRows.value || []
  if (isLogin.value) return rows
  if (rows.length > 5) return rows.slice(0, 5)
  if (rows.length > 0) return rows.slice(0, Math.ceil(rows.length / 2))
  return []
})

// 登录后重新拉取
watch(isLogin, (loggedIn) => { if (loggedIn && selectedTab.value) fetchTableData(selectedTab.value, {}) })

// 切换表：重置过滤与排序
watch(selectedTab, () => {
  Object.keys(filters).forEach(k => delete filters[k])
  sortColumn.value = ''
  sortOrder.value = 'asc'
})

const applyFilters = async () => {
  if (!selectedTab.value) return
  isLoading.value = true
  const sqlConditions = {}
  const fields = tableInfo[selectedTab.value]?.fields || {}

  for (const [col, type] of Object.entries(fields)) {
    const typeLower = String(type || '').toLowerCase()
    const val = filters[col]
    const startVal = filters[col + '_start']
    const endVal = filters[col + '_end']
    const minVal = filters[col + '_min']
    const maxVal = filters[col + '_max']

    if (typeLower.includes('varchar') || typeLower.includes('text') || typeLower.includes('char')) {
      if (val && String(val).trim()) sqlConditions[col] = { op: 'like', value: `%${String(val).trim()}%` }
    } else if (typeLower.includes('date') || typeLower.includes('time')) {
      if (startVal && endVal) {
        sqlConditions[col] = { op: '>=', value: startVal }
        // 结束值<=由后端处理或你在后端扩展
      } else if (startVal) sqlConditions[col] = { op: '>=', value: startVal }
      else if (endVal) sqlConditions[col] = { op: '<=', value: endVal }
    } else if (typeLower.includes('int') || typeLower.includes('float') || typeLower.includes('double') || typeLower.includes('number') || typeLower.includes('decimal')) {
      if (minVal !== undefined && minVal !== null && minVal !== '') sqlConditions[col] = { op: '>=', value: minVal }
      if (maxVal !== undefined && maxVal !== null && maxVal !== '') sqlConditions[col] = { op: '<=', value: maxVal }
    } else {
      if (val && String(val).trim()) sqlConditions[col] = { op: '==', value: String(val).trim() }
    }
  }

  try {
    const token = getToken();
    const axiosConfig = token ? { headers: { 'Authorization': `Token ${token}` } } : {};
    const res = await axios.post('/api/get_sql_data', {
      sql_task: 'fetch_sql_data',
      sql_table_name: selectedTab.value,
      sql_conditions: sqlConditions
    }, axiosConfig)
    tableData[selectedTab.value] = res.data.data
    showOverview.value = false
  } catch (e) {
    console.error('Failed to apply filters:', e)
  } finally {
    isLoading.value = false
  }
}

const fetchSearchResult = async () => {
  if (searchStore.params) {
    try {
      const res = await axios.post('/api/chat_func', searchStore.params)
      searchStore.setResult(res)
      searchResult.value = res

      agentMessage.value = (res?.data?.agent_message || '').trim()
      if ((res.code === 200 || res.code === '200') && res.data && res.data.reference_list) {
        const refData = res.data.reference_list
        if (refData.table_name) {
          selectedTab.value = refData.table_name
          if (!tabs.value.includes(refData.table_name)) tabs.value.push(refData.table_name)
          if (refData.cols_type) tableInfo[refData.table_name] = { fields: refData.cols_type }
          if (refData.content) tableData[refData.table_name] = refData.content
        }
      } else {
        console.log('No reference data found or invalid response structure')
      }
    } catch (e) {
      searchResult.value = { code: 500, message: 'Failed to fetch search result.', error: e.message || 'Network error' }
    } finally {
      searchStore.clear()
    }
  }
}

onMounted(() => {
  if (searchStore.params) fetchSearchResult()
})

// 登录注册
const signInIdentifier = ref('')
const signInPassword = ref('')
const signUpEmail = ref('')
const signUpPassword = ref('')
const signUpPasswordConfirm = ref('')
const signUpUserGroup = ref('normal_user')

function getCSRFToken() {
  const name = 'csrftoken'
  const cookies = document.cookie.split(';')
  for (let i = 0; i < cookies.length; i++) {
    const cookie = cookies[i].trim()
    if (cookie.startsWith(name + '=')) return decodeURIComponent(cookie.substring(name.length + 1))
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
    } else {
      alert(response.data.message || '用户名或密码错误')
    }
  } catch (error) {
    if (error.response?.data?.errors) alert(JSON.stringify(error.response.data.errors))
    else alert(error.response?.data?.message || '登录错误')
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
    if (error.response?.data?.errors) alert(JSON.stringify(error.response.data.errors))
    else alert(error.response?.data?.message || '注册错误')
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
    }
  } catch (error) { /* ignore */ }
}

const resetForms = () => {
  signInIdentifier.value = ''
  signInPassword.value = ''
  signUpEmail.value = ''
  signUpPassword.value = ''
  signUpPasswordConfirm.value = ''
  signUpUserGroup.value = 'normal_user'
}

const handleSearchSubmit = (searchData) => {
  searchStore.setParams({
    question: searchData.text,
    rag: searchData.rag,
    sql: searchData.sql
  })
  fetchSearchResult()
}

// ====== 单文件内轻量“单元格渲染”局部组件 ======
const CellText = (props) => {
  return h(
    'div',
    { class: 'truncate', title: String(props.title ?? '') },
    String(props.value ?? '')
  )
}

const CellUrl = (props) => {
  const raw = String(props.value ?? '')
  const href = raw.startsWith('http') ? raw : (raw ? 'http://' + raw : '')
  const label = raw.replace(/^https?:\/\//i, '')
  return h(
    'a',
    {
      href,
      target: '_blank',
      rel: 'noopener',
      class: 'truncate text-blue-600 hover:underline',
      title: String(props.title ?? '')
    },
    label
  )
}

const CellArray = (props) => {
  const items = Array.isArray(props.value) ? props.value : []
  return h(
    'div',
    { class: 'flex flex-wrap gap-1.5', title: String(props.title ?? '') },
    items.map((item, i) =>
      h(
        'span',
        {
          key: i,
          class:
            'px-2 py-0.5 rounded-full border border-neutral-200 bg-neutral-50 text-[11px] leading-5 max-w-[160px] truncate'
        },
        String(item)
      )
    )
  )
}

const CellObject = (props) => {
  let preview = ''
  try {
    preview = JSON.stringify(props.value)
  } catch {
    preview = String(props.value ?? '')
  }
  return h(
    'div',
    { class: 'truncate font-mono text-[12px]', title: preview },
    preview
  )
}


</script>

<style scoped>
.crunch-scroll { cursor: grab; }
.crunch-scroll.dragging { cursor: grabbing; }
.crunch-scroll::-webkit-scrollbar { height: 10px; }
.crunch-scroll::-webkit-scrollbar-track { background: #f2f4f7; border-radius: 999px; }
.crunch-scroll::-webkit-scrollbar-thumb { background: #d0d5dd; border-radius: 999px; }
.crunch-scroll::-webkit-scrollbar-thumb:hover { background: #c3c9d2; }
</style>
