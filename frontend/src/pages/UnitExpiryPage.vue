<template>
  <PageHeader :title="__('Unit expiry')" />
  <div class="min-w-0 flex-1 overflow-auto px-4 py-3" data-testid="unit-expiry">
    <div class="mb-3 flex flex-wrap items-end gap-2">
      <FormControl v-model="days" type="select" :label="__('Due within')" :options="dayOptions" data-testid="ue-days" @update:model-value="load" />
    </div>
    <div v-if="error" class="mb-3 rounded bg-red-50 p-2.5 text-red-700" data-testid="ue-error">{{ error }}</div>
    <p v-if="loaded && !rows.length" class="text-ink-gray-5" data-testid="ue-empty">{{ __('No warranty, service, insurance or registration dates are due.') }}</p>
    <table v-if="rows.length" class="w-full max-w-4xl border-collapse">
      <thead>
        <tr>
          <th v-for="h in ['Unit', 'Document', 'Expires on', 'Status']" :key="h" :class="th">{{ __(h) }}</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="r in rows" :key="r.unit + r.document" data-testid="ue-row">
          <td :class="td"><router-link :to="{ name: 'Unit360', params: { name: r.unit } }" class="text-ink-blue-3 hover:underline">{{ r.unit }}</router-link></td>
          <td :class="td">{{ r.label }}</td>
          <td :class="td">{{ fmtDate(r.expires_on) }}</td>
          <td :class="td"><Badge :label="status(r).text" :theme="status(r).theme" /></td>
        </tr>
      </tbody>
    </table>
  </div>
</template>

<script setup>
import { Badge, FormControl } from 'frappe-ui'
import { onMounted, ref } from 'vue'
import PageHeader from '../components/PageHeader.vue'
import { api } from '../lib/api'
import { fmtDate } from '../lib/format'
import { __ } from '../lib/translate'

const th = 'bg-surface-gray-1 px-2.5 py-1.5 text-start text-sm font-medium text-ink-gray-5'
const td = 'border-b px-2.5 py-2 text-ink-gray-7'
const days = ref(30)
const rows = ref([])
const loaded = ref(false)
const error = ref('')
const dayOptions = [30, 60, 90, 180].map((d) => ({ label: __('{0} days', [d]), value: d }))
const today = new Date().toISOString().slice(0, 10)
const status = (r) =>
  String(r.expires_on).slice(0, 10) < today
    ? { text: __('Expired'), theme: 'red' }
    : { text: __('Due soon'), theme: 'orange' }

async function load() {
  error.value = ''
  try {
    rows.value = await api('unit.expiring_documents', { days: Number(days.value) })
    loaded.value = true
  } catch (e) {
    error.value = e.messages?.[0] || e.message
  }
}
onMounted(load)
</script>
