import { defineStore } from 'pinia'
import { ref } from 'vue'

export const useSearchStore = defineStore('search', () => {
  const params = ref(null)
  const result = ref(null)
  function setParams(newParams) {
    params.value = newParams
  }
  function setResult(newResult) {
    result.value = newResult
  }
  function clear() {
    params.value = null
    result.value = null
  }
  return { params, result, setParams, setResult, clear }
}) 