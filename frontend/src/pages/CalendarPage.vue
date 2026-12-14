<template>
  <PageHeader :title="__('Calendar')">
    <Button :aria-label="__('Previous month')" data-testid="cal-prev" @click="shift(-1)">‹</Button>
    <span class="min-w-32 text-center text-sm font-medium" data-testid="cal-month">{{ label }}</span>
    <Button :aria-label="__('Next month')" data-testid="cal-next" @click="shift(1)">›</Button>
  </PageHeader>
  <div class="flex-1 overflow-auto p-4">
    <ErrorLine :message="error" />
    <div class="grid grid-cols-7 gap-px rounded border bg-outline-gray-2 text-xs" data-testid="cal-grid">
      <div v-for="d in days" :key="d.iso" class="min-h-20 bg-surface-white p-1">
        <div class="mb-1 text-ink-gray-5">{{ d.n }}</div>
        <router-link v-for="o in d.orders" :key="o.name" :to="{ name: 'Order', params: { name: o.name } }" class="mb-0.5 block truncate rounded bg-surface-blue-2 px-1 text-ink-blue-3">{{ o.customer_name || o.name }}</router-link>
      </div>
    </div>
  </div>
</template>
<script setup>
import { Button } from 'frappe-ui'
import { computed, onMounted, ref } from 'vue'
import ErrorLine from '../components/ErrorLine.vue'
import PageHeader from '../components/PageHeader.vue'
import { __ } from '../lib/translate'
import { useApi } from '../lib/use'

const today = new Date()
const month = ref(new Date(today.getFullYear(), today.getMonth(), 1))
const { data, error, run } = useApi('calendar', [])
const label = computed(() => month.value.toLocaleString(document.documentElement.lang || undefined, { month: 'long', year: 'numeric' }))
const pad = (n) => String(n).padStart(2, '0')
const days = computed(() => {
  const y = month.value.getFullYear(), m = month.value.getMonth()
  const count = new Date(y, m + 1, 0).getDate()
  return Array.from({ length: count }, (_, i) => {
    const iso = `${y}-${pad(m + 1)}-${pad(i + 1)}`
    const orders = (data.value || []).filter((o) => String(o.start_datetime).slice(0, 10) <= iso && (!o.end_datetime || String(o.end_datetime).slice(0, 10) >= iso))
    return { n: i + 1, iso, orders }
  })
})
function load() {
  const y = month.value.getFullYear(), m = month.value.getMonth()
  return run({ start: `${y}-${pad(m + 1)}-01 00:00:00`, end: `${new Date(y, m + 1, 1).getFullYear()}-${pad(new Date(y, m + 1, 1).getMonth() + 1)}-01 00:00:00` })
}
function shift(n) {
  month.value = new Date(month.value.getFullYear(), month.value.getMonth() + n, 1)
  load()
}
onMounted(load)
</script>
