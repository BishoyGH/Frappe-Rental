<template>
  <div v-if="open" class="fixed inset-0 z-50 grid place-items-start justify-center bg-black/30 pt-24" data-testid="palette" @click.self="close">
    <div class="w-full max-w-lg overflow-hidden rounded-lg border bg-surface-white shadow-xl" role="dialog" :aria-label="__('Search')">
      <input
        ref="input"
        :aria-label="__('Search')"
        v-model="query"
        type="search"
        class="w-full border-b px-4 py-3 outline-none"
        :placeholder="__('Search bookings, customers, units, items')"
        data-testid="palette-input"
        @keydown.esc="close"
        @keydown.down.prevent="move(1)"
        @keydown.up.prevent="move(-1)"
        @keydown.enter.prevent="go(results[active])"
      />
      <ul class="max-h-80 overflow-auto" role="listbox" :aria-label="__('Results')" data-testid="palette-results">
        <li
          v-for="(r, i) in results"
          :key="r.doctype + r.name"
          class="flex cursor-pointer items-center gap-3 px-4 py-2"
          :class="i === active ? 'bg-surface-gray-2' : ''"
          role="option"
          tabindex="-1"
          :aria-selected="i === active"
          data-testid="palette-result"
          @click="go(r)"
        >
          <span class="w-20 text-xs text-ink-gray-5">{{ r.type }}</span>
          <span class="truncate">{{ r.title }}</span>
          <span class="ms-auto text-xs text-ink-gray-5">{{ r.name }}</span>
        </li>
        <li v-if="query.length >= 2 && !results.length && !loading" class="px-4 py-3 text-ink-gray-5">{{ __('Nothing found') }}</li>
      </ul>
    </div>
  </div>
</template>

<script setup>
import { nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { api } from '../lib/api'
import { __ } from '../lib/translate'

const router = useRouter()
const open = ref(false)
const query = ref('')
const results = ref([])
const active = ref(0)
const loading = ref(false)
const input = ref(null)
let timer = null

function close() {
  open.value = false
  query.value = ''
  results.value = []
}
function move(step) {
  if (results.value.length) active.value = (active.value + step + results.value.length) % results.value.length
}
function go(r) {
  if (!r) return
  close()
  router.push(r.route)
}
function onKey(e) {
  if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
    e.preventDefault()
    open.value = true
    nextTick(() => input.value && input.value.focus())
  }
}
watch(query, (q) => {
  clearTimeout(timer)
  active.value = 0
  if (q.trim().length < 2) {
    results.value = []
    return
  }
  timer = setTimeout(async () => {
    loading.value = true
    try {
      results.value = await api('ops.search', { query: q.trim() })
    } catch {
      results.value = []
    } finally {
      loading.value = false
    }
  }, 200)
})
onMounted(() => window.addEventListener('keydown', onKey))
onBeforeUnmount(() => window.removeEventListener('keydown', onKey))
</script>
