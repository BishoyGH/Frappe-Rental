<template>
  <PageHeader :title="__('Provider payouts')" />
  <div class="min-w-0 flex-1 overflow-auto px-4 py-3" data-testid="payouts">
    <div class="mb-4 flex flex-wrap items-end gap-2">
      <FormControl v-model="form.unit" type="select" :label="__('Provider')" :options="providers" data-testid="po-unit" />
      <FormControl v-model="form.from" type="date" :label="__('From')" data-testid="po-from" />
      <FormControl v-model="form.to" type="date" :label="__('To')" data-testid="po-to" />
      <Button :label="__('Preview statement')" data-testid="po-preview" @click="preview" />
      <Button variant="solid" :label="__('Create payout')" :disabled="!form.unit || !form.from || !form.to" data-testid="po-create" @click="create" />
    </div>
    <div v-if="error" class="mb-3 rounded bg-red-50 p-2.5 text-red-700" data-testid="po-error">{{ error }}</div>
    <div v-if="stmt" class="mb-5 max-w-3xl rounded border p-3" data-testid="po-statement">
      <h3 class="mb-1 font-semibold">{{ __('Statement') }}: {{ stmt.rental_unit }}, {{ fmtDate(stmt.from_date) }} → {{ fmtDate(stmt.to_date) }}</h3>
      <div class="flex justify-between"><span>{{ __('Gross') }}</span><span data-testid="po-gross">{{ fmtMoney(stmt.gross) }}</span></div>
      <div class="flex justify-between"><span>{{ __('Commission') }} ({{ stmt.commission_percent }}%)</span><span>{{ fmtMoney(stmt.commission) }}</span></div>
      <div class="flex justify-between font-semibold"><span>{{ __('Net payable') }}</span><span data-testid="po-net">{{ fmtMoney(stmt.net) }}</span></div>
      <div v-for="l in stmt.lines" :key="l.booking" class="flex justify-between border-t py-1 text-sm text-ink-gray-6"><span>{{ l.booking }} · {{ fmtDate(l.date) }}</span><span>{{ fmtMoney(l.amount) }}</span></div>
      <p v-if="!stmt.lines.length" class="mt-1 text-ink-gray-5">{{ __('No bookings in this period.') }}</p>
    </div>
    <p v-if="loaded && !rows.length" class="text-ink-gray-5" data-testid="po-empty">{{ __('No payouts yet.') }}</p>
    <table v-if="rows.length" class="w-full max-w-4xl border-collapse">
      <thead><tr><th v-for="h in ['Payout', 'Provider', 'Period', 'Gross', 'Net', 'Status', '']" :key="h" :class="th">{{ __(h) }}</th></tr></thead>
      <tbody>
        <tr v-for="r in rows" :key="r.name" data-testid="po-row">
          <td :class="td">{{ r.name }}</td>
          <td :class="td">{{ r.rental_unit }}</td>
          <td :class="td">{{ fmtDate(r.from_date) }} → {{ fmtDate(r.to_date) }}</td>
          <td :class="td">{{ fmtMoney(r.gross) }}</td>
          <td :class="td">{{ fmtMoney(r.net) }}</td>
          <td :class="td"><Badge :label="__(r.status)" :theme="r.status === 'Paid' ? 'green' : 'orange'" /></td>
          <td :class="td">
            <Button size="sm" :label="__('Statement')" data-testid="po-open" @click="open(r.name)" />
            <Button v-if="r.status !== 'Paid'" size="sm" class="ms-1" :label="__('Mark paid')" data-testid="po-paid" @click="paid(r.name)" />
          </td>
        </tr>
      </tbody>
    </table>
    <div v-if="doc" class="mt-5 max-w-3xl rounded border p-3" data-testid="po-doc">
      <div class="mb-1 flex items-center justify-between">
        <h3 class="font-semibold">{{ __('Self-billing statement') }} {{ doc.name }}</h3>
        <Button size="sm" :label="__('Download CSV')" data-testid="po-csv" @click="download" />
      </div>
      <div class="text-sm text-ink-gray-6">{{ doc.unit_name }} · {{ fmtDate(doc.from_date) }} → {{ fmtDate(doc.to_date) }}</div>
      <div v-for="l in doc.lines" :key="l.booking" class="flex justify-between border-b py-1"><span>{{ l.booking }} · {{ l.customer }} · {{ fmtDate(l.date) }}</span><span>{{ fmtMoney(l.amount) }}</span></div>
      <div class="mt-1 flex justify-between"><span>{{ __('Net payable') }}</span><span class="font-semibold">{{ fmtMoney(doc.net) }}</span></div>
    </div>
  </div>
</template>

<script setup>
import { Badge, Button, FormControl } from 'frappe-ui'
import { onMounted, ref } from 'vue'
import PageHeader from '../components/PageHeader.vue'
import { api } from '../lib/api'
import { fmtDate, fmtMoney } from '../lib/format'
import { __ } from '../lib/translate'

const th = 'bg-surface-gray-1 px-2.5 py-1.5 text-start text-sm font-medium text-ink-gray-5'
const td = 'border-b px-2.5 py-2 text-ink-gray-7'
const form = ref({ unit: '', from: '', to: '' })
const providers = ref([{ label: '', value: '' }])
const rows = ref([])
const stmt = ref(null)
const doc = ref(null)
const loaded = ref(false)
const error = ref('')
const errText = (e) => e.messages?.[0] || e.message || __('Something went wrong')

async function load() {
  rows.value = await api('contract_ops.payout_list')
  loaded.value = true
}
async function guard(fn) {
  error.value = ''
  try {
    await fn()
  } catch (e) {
    error.value = errText(e)
  }
}
const preview = () => guard(async () => {
  stmt.value = await api('contract_ops.payout_statement', { rental_unit: form.value.unit, from_date: form.value.from, to_date: form.value.to })
})
const create = () => guard(async () => {
  await api('contract_ops.create_payout', { rental_unit: form.value.unit, from_date: form.value.from, to_date: form.value.to })
  await load()
})
const paid = (name) => guard(async () => {
  await api('contract_ops.mark_payout_paid', { name })
  await load()
})
const open = (name) => guard(async () => {
  doc.value = await api('contract_ops.payout_document', { name })
})
function download() {
  const url = URL.createObjectURL(new Blob([doc.value.csv], { type: 'text/csv' }))
  const a = Object.assign(document.createElement('a'), { href: url, download: `${doc.value.name}.csv` })
  a.click()
  URL.revokeObjectURL(url)
}
onMounted(() => guard(async () => {
  const units = await api('contract_ops.provider_unit_list')
  providers.value = [{ label: '', value: '' }, ...units.map((u) => ({ label: u.unit_name || u.name, value: u.name }))]
  await load()
}))
</script>
