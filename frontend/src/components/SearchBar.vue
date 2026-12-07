<template>
  <div class="search-bar flex flex-col items-center py-6 mt-[10px]">
    <div class="w-full flex flex-col gap-2 w-[900px]">
      <div class="relative w-full">
        <input
          v-model="searchText"
          @keyup.enter="submitSearch"
          type="text"
          class="search-bar-input w-full px-4 py-3 rounded-lg border border-neutral-300 focus:outline-none focus:ring-2 focus:ring-primary text-base pr-24"
          placeholder="搜索资讯"
        />
        <button
          class="search-bar-btn absolute right-5 top-1/2 -translate-y-1/2 px-6 py-2 rounded-lg font-medium transition-colors duration-200 focus:outline-none text-white"
          @click="submitSearch"
          type="button"
        >
          <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="1.5" stroke="currentColor" class="size-6">
            <path stroke-linecap="round" stroke-linejoin="round" d="m21 21-5.197-5.197m0 0A7.5 7.5 0 1 0 5.196 5.196a7.5 7.5 0 0 0 10.607 10.607Z" />
          </svg>

        </button>
      </div>
      <div v-if="props.showButtons" class="flex gap-4 mt-2 justify-center">
        <button
          :class="ragActive ? 'bg-primary text-white active-color-btn' : 'deactive-color-btn bg-neutral-200 text-secondary'"
          class="px-6 py-2 rounded-lg font-medium transition-colors duration-200 z-10"
          @click="toggleRag"
          type="button"
        >
          RAG
        </button>
        <button
          :class="sqlActive ? 'bg-primary text-white active-color-btn' : 'deactive-color-btn bg-neutral-200 text-secondary'"
          class="px-6 py-2 rounded-lg font-medium transition-colors duration-200 z-10"
          @click="toggleSql"  
          type="button"
        >
          SQL
        </button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, watch, defineProps, defineEmits } from 'vue'
import axios from 'axios'
import { useRouter } from 'vue-router'
import { useSearchStore } from '../composables/useSearchStore'

const props = defineProps({
  rag: { type: Boolean, default: true },
  sql: { type: Boolean, default: false },
  showButtons: { type: Boolean, default: true }
})
const emit = defineEmits(['submit_search', 'rag-click', 'sql-click'])

const searchText = ref('')
const ragActive = ref(props.rag)
const sqlActive = ref(props.sql)
const router = useRouter();
const searchStore = useSearchStore();

watch(() => props.rag, (val) => { ragActive.value = val })
watch(() => props.sql, (val) => { sqlActive.value = val })

const toggleRag = () => {
  emit('rag-click');
};
const toggleSql = () => {
  emit('sql-click');
};

const submitSearch = async () => {
  // Check if search text is empty or only contains whitespace
  if (!searchText.value || searchText.value.trim() === '') {
    alert('搜索内容不能为空，请输入关键词。');
    return;
  }
  
  const payload = {
    question: searchText.value,
    rag: ragActive.value,
    sql: sqlActive.value
  };
  searchStore.setParams(payload);
  if (sqlActive.value) {
    router.push('/database');
  } else if (ragActive.value) {
    router.push('/news');
  }
  emit('submit_search', {
    text: searchText.value,
    rag: ragActive.value,
    sql: sqlActive.value
  })
}
</script>

<style scoped>
.search-bar input {
  box-shadow: 0 1px 2px rgba(0,0,0,0.03);
}
.bg-primary {
  background-color: #063cff;
}
.text-primary {
  color: #063cff;
}
.text-secondary {
  color: #666;
}
</style> 