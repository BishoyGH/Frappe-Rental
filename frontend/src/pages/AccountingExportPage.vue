<template>
  <PageHeader :title="__('Accounting export')" />
  <div class="min-w-0 flex-1 overflow-auto px-4 py-3" data-testid="export-page">
    <p class="mb-3 text-sm text-ink-gray-5">{{ __('Download the journal of rental invoices as CSV, to load into Xero or QuickBooks.') }}</p>
    <div v-if="error" class="mb-3 rounded bg-red-50 p-2.5 text-red-700" data-testid="export-error">{{ error }}</div>
    <div class="mb-3 grid max-w-3xl grid-cols-3 items-end gap-3">
      <FormControl v-model="from" type="date" :label="__('From')" data-testid="export-from" @update:model-value="load" />
      <FormControl v-model="to" type="date" :label="__('To')" data-testid="export-to" @update:model-value="load" />
      <FormControl v-model="format" type="select" :label="__('Format')" :options="formats" data-testid="export-format" />
    </div>
    <div v-if="summary" class="mb-3 max-w-3xl rounded bg-surface-gray-1 p-3" data-testid="export-summary">
      {{ __('{0} invoices, {1} ledger lines. Debit {2}, credit {3}.', [summary.invoices, summary.lines, summary.debit, summary.credit]) }}
    </div>
    <Button variant="solid" :label="__('Download CSV')" :disabled="!summary || !summary.lines" data-testid="export-download" @click="download" />
  </div>
</template>

<script setup>
import { Button, FormControl } from 'frappe-ui'
import { onMounted, ref } from 'vue'
import PageHeader from '../components/PageHeader.vue'
import { api } from '../lib/api'
import { __ } from '../lib/translate'

const today = new Date()
const iso = (d) => d.toISOString().slice(0, 10)
const from = ref(iso(new Date(today.getTime() - 30 * 864e5)))
const to = ref(iso(today))
const format = ref('generic')
const formats = [
  { label: __('Generic journal'), value: 'generic' },
  { label: 'Xero', value: 'xero' },
  { label: 'QuickBooks', value: 'quickbooks' },
]
const summary = ref(null)
const error = ref('')
const errText = (e) => e.messages?.[0] || e.message || __('Something went wrong')

async function load() {
  try {
    error.value = ''
    summary.value = await api('accounting_export.preview', { from_date: from.value, to_date: to.value })
  } catch (e) {
    summary.value = null
    error.value = errText(e)
  }
}
async function download() {
  try {
    const text = await api('accounting_export.download', { from_date: from.value, to_date: to.value, format: format.value })
    const url = URL.createObjectURL(new Blob([text], { type: 'text/csv' }))
    const a = Object.assign(document.createElement('a'), { href: url, download: `journal-${format.value}-${from.value}-${to.value}.csv` })
    a.click()
    URL.revokeObjectURL(url)
  } catch (e) {
    error.value = errText(e)
  }
}
onMounted(load)
</script>
