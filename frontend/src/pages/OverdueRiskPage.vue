<template>
  <PageHeader :title="__('Overdue risk')" />
  <div class="min-w-0 flex-1 overflow-auto px-4 py-3" data-testid="overdue-risk">
    <p class="mb-3 max-w-3xl text-ink-gray-6">{{ __('Score from 0 to 100 built from open overdue invoices, how long the oldest has been overdue, and how often the customer paid late before.') }}</p>
    <div v-if="error" class="mb-3 rounded bg-red-50 p-2.5 text-red-700" data-testid="or-error">{{ error }}</div>
    <p v-if="loaded && !rows.length" class="text-ink-gray-5" data-testid="or-empty">{{ __('No customers at risk.') }}</p>
    <table v-if="rows.length" class="w-full max-w-4xl border-collapse">
      <thead><tr><th v-for="h in ['Customer', 'Score', 'Level', 'Open overdue', 'Amount', 'Oldest (days)', 'Late payments']" :key="h" :class="th">{{ __(h) }}</th></tr></thead>
      <tbody>
        <tr v-for="r in rows" :key="r.customer" data-testid="or-row">
          <td :class="td">{{ r.customer }}</td>
          <td :class="td">{{ r.score }}</td>
          <td :class="td"><Badge :label="__(r.level)" :theme="theme[r.level]" /></td>
          <td :class="td">{{ r.open_overdue }}</td>
          <td :class="td">{{ r.overdue_amount }}</td>
          <td :class="td">{{ r.oldest_days_overdue }}</td>
          <td :class="td">{{ r.late_payments }} / {{ r.payments }}</td>
        </tr>
      </tbody>
    </table>
  </div>
</template>

<script setup>
import { Badge } from 'frappe-ui'
import { onMounted, ref } from 'vue'
import PageHeader from '../components/PageHeader.vue'
import { api } from '../lib/api'
import { __ } from '../lib/translate'

const th = 'bg-surface-gray-1 px-2.5 py-1.5 text-start text-sm font-medium text-ink-gray-5'
const td = 'border-b px-2.5 py-2 text-ink-gray-7'
const theme = { Low: 'green', Medium: 'orange', High: 'red' }
const rows = ref([])
const loaded = ref(false)
const error = ref('')
onMounted(async () => {
  try {
    rows.value = await api('contract_ops.overdue_risk_ranking', { limit: 50 })
    loaded.value = true
  } catch (e) {
    error.value = e.messages?.[0] || e.message || __('Something went wrong')
  }
})
</script>
