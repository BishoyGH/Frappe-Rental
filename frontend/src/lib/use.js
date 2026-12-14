import { ref } from 'vue'
import { api } from './api'

// Run an API call into refs: data, loading, error. Keeps every screen's loading and error state the same.
export function useApi(method, fallback = null) {
  const data = ref(fallback)
  const loading = ref(false)
  const error = ref('')
  async function run(params = {}) {
    loading.value = true
    error.value = ''
    try {
      data.value = await api(method, params)
    } catch (e) {
      error.value = e?.messages?.join(' ') || e?.message || String(e)
    } finally {
      loading.value = false
    }
    return data.value
  }
  return { data, loading, error, run }
}

export const toServer = (v) => (v ? v.replace('T', ' ') + (v.length === 16 ? ':00' : '') : '')
export const inputClass = 'rounded border border-outline-gray-2 bg-surface-white px-2 py-1.5 text-sm'
export function localInput(date) {
  const p = (n) => String(n).padStart(2, '0')
  return `${date.getFullYear()}-${p(date.getMonth() + 1)}-${p(date.getDate())}T${p(date.getHours())}:00`
}
