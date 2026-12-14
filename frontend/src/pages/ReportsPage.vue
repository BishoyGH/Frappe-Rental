<template>
  <PageHeader :title="__('Reports')" :hint="__('Numbers at a glance, then the full reports.')" />
  <div class="flex-1 space-y-6 overflow-auto p-4 text-sm">
    <ErrorLine :message="error" />
    <div class="grid grid-cols-2 gap-3 sm:grid-cols-4" data-testid="report-cards">
      <div v-for="c in cards" :key="c[0]" class="rounded border p-3"><div class="text-ink-gray-5">{{ c[0] }}</div><div class="text-xl font-semibold">{{ c[1] }}</div></div>
    </div>
    <ul class="divide-y rounded border" data-testid="report-list">
      <li v-for="r in data?.reports || []" :key="r" class="p-2"><a :href="`/app/query-report/${encodeURIComponent(r)}`" class="text-ink-blue-3 hover:underline">{{ __(r) }}</a></li>
    </ul>
    <p><a href="/app/rental" class="text-ink-blue-3 hover:underline">{{ __('Open the Rental workspace') }}</a></p>
  </div>
</template>
<script setup>
import { computed, onMounted } from 'vue'
import ErrorLine from '../components/ErrorLine.vue'
import PageHeader from '../components/PageHeader.vue'
import { __ } from '../lib/translate'
import { useApi } from '../lib/use'

const { data, error, run } = useApi('reports_hub')
const cards = computed(() => {
  const k = data.value?.cards
  return k ? [[__('Active orders'), k.active_orders], [__('Overdue returns'), k.overdue_returns], [__('Revenue this month'), k.revenue_this_month], [__('Deposits held'), k.deposits_held]] : []
})
onMounted(run)
</script>
