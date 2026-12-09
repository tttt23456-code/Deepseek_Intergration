<template>
  <div class="relative z-10 h-[calc(100vh-80px)] bg-gray-50 flex flex-col">
    <!-- 顶部栏 -->
    <header class="bg-white border-b border-gray-200 px-6 py-4 flex items-center justify-between shadow-sm">
      <div class="flex items-center gap-3">
        <h1 class="text-xl font-bold text-gray-800">个人知识库 RAG 问答</h1>
        <span class="text-xs px-2 py-0.5 bg-blue-50 text-blue-600 rounded-full font-medium">
          Zhipu Embedding-3 + DeepSeek
        </span>
      </div>
      <div class="flex items-center gap-4 text-sm text-gray-600">
        <label class="flex items-center gap-2">
          <span>检索片段数 (k):</span>
          <select
            v-model.number="topK"
            class="border border-gray-300 rounded-md px-2 py-1 bg-white focus:outline-none focus:ring-2 focus:ring-blue-500"
          >
            <option :value="2">2</option>
            <option :value="3">3</option>
            <option :value="5">5</option>
            <option :value="8">8</option>
          </select>
        </label>
        <button
          @click="syncKnowledgeBase"
          :disabled="syncing"
          class="px-3 py-1.5 bg-emerald-50 text-emerald-700 hover:bg-emerald-100 disabled:opacity-50 border border-emerald-200 rounded-lg text-xs font-medium transition"
        >
          {{ syncing ? '同步中...' : '同步本地目录' }}
        </button>
        <button
          @click="messages = []"
          class="text-gray-500 hover:text-red-500 transition"
        >
          清空对话
        </button>
        <button
       @click="syncNotion"
       :disabled="syncingNotion"
       class="px-3 py-1.5 bg-indigo-50 text-indigo-700 hover:bg-indigo-100 disabled:opacity-50 border border-indigo-200 rounded-lg text-xs font-medium transition"
     >
       {{ syncingNotion ? '同步 Notion 中...' : '同步 Notion' }}
     </button>
      </div>
    </header>

    <!-- 对话内容区 -->
    <main ref="chatContainer" class="flex-1 overflow-y-auto px-4 py-6 max-w-4xl w-full mx-auto space-y-6">
      <div v-if="messages.length === 0" class="text-center text-gray-400 mt-24 space-y-2">
        <p class="text-lg font-medium text-gray-600">知识库已就绪</p>
        <p class="text-sm">输入问题，系统将自动检索本地 PDF 向量库并由 DeepSeek 生成回答。</p>
      </div>

      <div
        v-for="(msg, idx) in messages"
        :key="idx"
        :class="['flex flex-col', msg.role === 'user' ? 'items-end' : 'items-start']"
      >
        <!-- 消息气泡 -->
        <div
          :class="[
            'max-w-[85%] rounded-2xl px-5 py-3.5 shadow-sm leading-relaxed text-sm',
            msg.role === 'user'
              ? 'bg-blue-600 text-white rounded-br-sm whitespace-pre-wrap'
              : msg.isError
                ? 'bg-red-50 text-red-700 border border-red-200 rounded-bl-sm whitespace-pre-wrap'
                : 'bg-white text-gray-800 border border-gray-200 rounded-bl-sm'
          ]"
        >
          <template v-if="msg.role === 'user' || msg.isError">
            {{ msg.content }}
          </template>
          <div v-else class="markdown-body" v-html="renderMarkdown(msg.content)"></div>
        </div>

        <!-- 引用来源折叠区 -->
        <div
          v-if="msg.role === 'assistant' && msg.sources && msg.sources.length > 0"
          class="mt-2 max-w-[85%] w-full"
        >
          <details class="bg-white border border-gray-200 rounded-xl px-4 py-2.5 text-xs text-gray-600 shadow-sm">
            <summary class="cursor-pointer font-medium text-blue-600 select-none">
              参考来源（共检索到 {{ msg.sources.length }} 个片段）
            </summary>
            <div class="mt-3 space-y-2.5 divide-y divide-gray-100">
              <div v-for="(src, sIdx) in msg.sources" :key="sIdx" class="pt-2 first:pt-0">
                <div class="font-semibold text-gray-700 mb-1">
                  [片段 {{ sIdx + 1 }}]
                  <span v-if="typeof src === 'object'">
                    {{ src.source || src.file || src.filename || '知识库文档' }}
                    <span v-if="src.page !== undefined" class="text-gray-400 font-normal">
                      （第 {{ src.page }} 页）
                    </span>
                  </span>
                </div>
                <p class="text-gray-500 leading-relaxed whitespace-pre-wrap">
                  {{ typeof src === 'string' ? src : (src.content || src.text || src.snippet || JSON.stringify(src)) }}
                </p>
              </div>
            </div>
          </details>
        </div>
      </div>

      <!-- 加载状态 -->
      <div v-if="loading" class="flex items-start">
        <div class="bg-white border border-gray-200 rounded-2xl rounded-bl-sm px-5 py-3.5 text-sm text-gray-500 shadow-sm flex items-center gap-2">
          <span class="inline-block w-2 h-2 bg-blue-500 rounded-full animate-bounce"></span>
          <span>正在检索知识库并调用 DeepSeek 生成回答...</span>
        </div>
      </div>
    </main>

    <!-- 底部输入框 -->
    <footer class="bg-white border-t border-gray-200 px-4 py-4">
      <div class="max-w-4xl mx-auto flex gap-3">
        <input
          v-model="question"
          @keyup.enter="sendQuestion"
          :disabled="loading"
          type="text"
          placeholder="请输入你的问题，按 Enter 发送..."
          class="flex-1 border border-gray-300 rounded-xl px-4 py-3 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500 disabled:bg-gray-100"
        />
        <button
          @click="sendQuestion"
          :disabled="loading || !question.trim()"
          class="bg-blue-600 hover:bg-blue-700 disabled:bg-gray-300 text-white font-medium px-6 py-3 rounded-xl text-sm transition"
        >
          {{ loading ? '生成中...' : '发送' }}
        </button>
      </div>
    </footer>
  </div>
</template>

<script setup>
import { ref, nextTick } from 'vue'
import { marked } from 'marked'

marked.setOptions({
  breaks: true,
  gfm: true
})

const renderMarkdown = (text) => {
  return marked.parse(text || '')
}

const question = ref('')
const topK = ref(3)
const loading = ref(false)
const syncing = ref(false)
const syncingNotion = ref(false)
const messages = ref([])
const chatContainer = ref(null)

const scrollToBottom = async () => {
  await nextTick()
  if (chatContainer.value) {
    chatContainer.value.scrollTop = chatContainer.value.scrollHeight
  }
}

const syncKnowledgeBase = async () => {
  if (syncing.value) return
  syncing.value = true
  try {
    const res = await fetch('/api/rag/sync/', { method: 'POST' })
    const data = await res.json()
    if (!res.ok) {
      throw new Error(data.error || ('同步失败 (' + res.status + ')'))
    }

    const tip = data.added_count > 0
      ? '同步完成：新增 ' + data.added_count + ' 份文档（' + data.added_chunks + ' 个切片），跳过 ' + data.skipped_count + ' 份未变动文档。'
      : '知识库已是最新状态（跳过 ' + data.skipped_count + ' 份未变动文档，0 Token 消耗）。'

    messages.value.push({ role: 'assistant', content: tip })
    await scrollToBottom()
  } catch (err) {
    messages.value.push({
      role: 'assistant',
      content: '同步出错：' + err.message,
      isError: true
    })
    await scrollToBottom()
  } finally {
    syncing.value = false
  }
}

const syncNotion = async () => {
  if (syncingNotion.value) return
  syncingNotion.value = true
  try {
    const res = await fetch('/api/rag/sync-notion/', { method: 'POST' })
    const data = await res.json()
    if (!res.ok) {
      throw new Error(data.error || ('Notion 同步失败 (' + res.status + ')'))
    }

    const tip = data.added_pages > 0
      ? 'Notion 同步完成：新增/更新 ' + data.added_pages + ' 篇笔记（' + data.added_chunks + ' 个切片），跳过 ' + data.skipped_pages + ' 篇未变动笔记。'
      : 'Notion 笔记已是最新状态（跳过 ' + data.skipped_pages + ' 篇未变动笔记，0 Token 消耗）。'

    messages.value.push({ role: 'assistant', content: tip })
    await scrollToBottom()
  } catch (err) {
    messages.value.push({
      role: 'assistant',
      content: 'Notion 同步出错：' + err.message,
      isError: true
    })
    await scrollToBottom()
  } finally {
    syncingNotion.value = false
  }
}

const sendQuestion = async () => {
  const q = question.value.trim()
  if (!q || loading.value) return

  const history = messages.value
    .filter((m) => !m.isError)
    .slice(-6)
    .map((m) => ({ role: m.role, content: m.content }))

  messages.value.push({ role: 'user', content: q })
  question.value = ''
  loading.value = true
  await scrollToBottom()

  try {
    const res = await fetch('/api/rag/ask/', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ question: q, k: topK.value, history })
    })

    const data = await res.json()
    if (!res.ok) {
      throw new Error(data.error || ('请求失败 (' + res.status + ')'))
    }

    messages.value.push({
      role: 'assistant',
      content: data.answer || '未获取到回答内容',
      sources: data.sources || []
    })
  } catch (err) {
    messages.value.push({
      role: 'assistant',
      content: '请求出错：' + err.message,
      isError: true
    })
  } finally {
    loading.value = false
    await scrollToBottom()
  }
}
</script>

<style scoped>
.markdown-body :deep(p) {
  margin-bottom: 0.6em;
}
.markdown-body :deep(p:last-child) {
  margin-bottom: 0;
}
.markdown-body :deep(ul) {
  list-style-type: disc;
  padding-left: 1.4em;
  margin: 0.5em 0;
}
.markdown-body :deep(ol) {
  list-style-type: decimal;
  padding-left: 1.4em;
  margin: 0.5em 0;
}
.markdown-body :deep(li) {
  margin-bottom: 0.25em;
}
.markdown-body :deep(strong) {
  font-weight: 600;
  color: #111827;
}
.markdown-body :deep(h1),
.markdown-body :deep(h2),
.markdown-body :deep(h3) {
  font-weight: 600;
  margin: 0.8em 0 0.4em;
  color: #111827;
}
.markdown-body :deep(code) {
  background-color: #f3f4f6;
  padding: 0.15em 0.35em;
  border-radius: 4px;
  font-size: 0.85em;
}
.markdown-body :deep(pre) {
  background-color: #1f2937;
  color: #f9fafb;
  padding: 0.8em 1em;
  border-radius: 8px;
  overflow-x: auto;
  margin: 0.6em 0;
}
.markdown-body :deep(pre code) {
  background-color: transparent;
  padding: 0;
  color: inherit;
}
.markdown-body :deep(table) {
  width: 100%;
  border-collapse: collapse;
  margin: 0.6em 0;
  font-size: 0.9em;
}
.markdown-body :deep(th),
.markdown-body :deep(td) {
  border: 1px solid #e5e7eb;
  padding: 0.45em 0.7em;
  text-align: left;
}
.markdown-body :deep(th) {
  background-color: #f9fafb;
  font-weight: 600;
}
</style>