<template>
  <PageHeader :title="__('Business reports')" icon="📊" :hint="__('Ready-made reports and figures for the kinds of business you installed. A pack appears when you install its industry and hides when you remove it. Pick a period, run a report, save the period for next time, or export it as CSV.')" />
  <div class="min-w-0 flex-1 overflow-auto px-4 py-3" data-testid="niche-reports">
    <div v-if="error" class="mb-3 rounded bg-red-50 p-2.5 text-red-700" data-testid="nr-error">{{ error }}</div>
    <div v-if="message" class="mb-3 rounded bg-green-50 p-2.5 text-green-800" data-testid="nr-message">{{ message }}</div>
    <div class="mb-3 flex flex-wrap gap-2" role="tablist">
      <Button v-for="p in packs" :key="p.key" :label="p.icon + ' ' + p.label" :variant="pack === p.key ? 'solid' : 'subtle'" :data-testid="'nr-pack-' + p.key" @click="choose(p.key)" />
    </div>

    <template v-if="current">
      <div class="mb-4 flex flex-wrap gap-3" data-testid="nr-cards">
        <div v-for="c in cards" :key="c.key" class="min-w-40 rounded border p-3" data-testid="nr-card">
          <div class="text-sm text-ink-gray-5">{{ c.label }}</div>
          <div class="text-xl font-semibold">{{ show(c) }}</div>
        </div>
      </div>

      <div class="mb-3 flex flex-wrap gap-2" data-testid="nr-reports">
        <Button v-for="r in current.reports" :key="r.key" :label="r.label" :variant="report === r.key ? 'solid' : 'outline'" :data-testid="'nr-report-' + r.key" @click="pick(r.key)" />
      </div>

      <div v-if="report" class="mb-3 flex flex-wrap items-end gap-2">
        <FormControl v-model="from" type="date" :label="__('From')" data-testid="nr-from" />
        <FormControl v-model="to" type="date" :label="__('To')" data-testid="nr-to" />
        <Button :label="__('Run')" variant="solid" data-testid="nr-run" @click="run" />
        <Button :label="__('Save this period')" data-testid="nr-save" @click="saveDates" />
        <Button :label="__('Last 7 days, saved')" data-testid="nr-save-days" @click="saveDays(7)" />
        <Button v-if="saved[report]" :label="__('Forget saved period')" data-testid="nr-clear" @click="clear" />
        <Button :label="__('Export CSV')" :disabled="!result" data-testid="nr-export" @click="exportCsv" />
      </div>

      <p v-if="result && !result.rows.length" class="text-ink-gray-5" data-testid="nr-empty">{{ __('No rows for this period.') }}</p>
      <table v-if="result && result.rows.length" class="w-full max-w-5xl border-collapse" data-testid="nr-table">
        <thead><tr><th v-for="c in result.columns" :key="c.key" class="border-b px-2.5 py-1.5 text-start text-sm text-ink-gray-5">{{ c.label }}</th></tr></thead>
        <tbody>
          <tr v-for="(r, i) in result.rows" :key="i" data-testid="nr-row">
            <td v-for="c in result.columns" :key="c.key" class="border-b px-2.5 py-1.5" :class="numeric(c) ? 'tabular-nums' : ''">{{ cell(r[c.key], c) }}</td>
          </tr>
        </tbody>
      </table>
    </template>
    <p v-else-if="loaded" class="text-ink-gray-5">{{ __('No reports are available for your role.') }}</p>
  </div>
</template>

<script setup>
import { Button, FormControl } from 'frappe-ui'
import { computed, onMounted, ref } from 'vue'
import PageHeader from '../components/PageHeader.vue'
import { api } from '../lib/api'
import { fmtDate, fmtMoney, fmtNumber } from '../lib/format'
import { __ } from '../lib/translate'

const packs = ref([])
const saved = ref({})
const pack = ref('')
const report = ref('')
const cards = ref([])
const result = ref(null)
const from = ref('')
const to = ref('')
const error = ref('')
const message = ref('')
const loaded = ref(false)

const current = computed(() => packs.value.find((p) => p.key === pack.value))
const numeric = (c) => ['Int', 'Float', 'Currency', 'Percent'].includes(c.type)

function show(c) {
  if (c.kind === 'money') return fmtMoney(c.value)
  if (c.kind === 'percent') return fmtNumber(c.value, 1) + '%'
  return typeof c.value === 'number' ? fmtNumber(c.value, 1) : c.value
}
function cell(v, c) {
  if (v === null || v === undefined || v === '') return '-'
  if (c.type === 'Currency') return fmtMoney(v)
  if (c.type === 'Date') return fmtDate(v)
  if (c.type === 'Datetime') return fmtDate(v, true)
  if (c.type === 'Percent') return fmtNumber(v, 1) + '%'
  if (c.type === 'Float') return fmtNumber(v, 2)
  return v
}
async function guard(fn) {
  error.value = ''
  message.value = ''
  try {
    await fn()
  } catch (e) {
    error.value = e.message
  }
}
async function choose(key) {
  pack.value = key
  report.value = ''
  result.value = null
  await guard(async () => {
    cards.value = await api('report_packs.cards', { pack: key })
  })
}
async function pick(key) {
  report.value = key
  from.value = ''
  to.value = ''
  await run()
}
async function run() {
  await guard(async () => {
    const params = { report: report.value }
    if (from.value) params.from_date = from.value
    if (to.value) params.to_date = to.value
    result.value = await api('report_packs.run', params)
    from.value = String(result.value.from_date).slice(0, 10)
    to.value = String(result.value.to_date).slice(0, 10)
  })
}
async function saveDates() {
  await guard(async () => {
    saved.value = await api('report_packs.save_filters', { report: report.value, from_date: from.value, to_date: to.value })
    message.value = __('Period saved for this report.')
  })
}
async function saveDays(days) {
  await guard(async () => {
    saved.value = await api('report_packs.save_filters', { report: report.value, days })
  })
  await run()
  message.value = __('Period saved for this report.')
}
async function clear() {
  await guard(async () => {
    saved.value = await api('report_packs.clear_filters', { report: report.value })
    message.value = __('Saved period removed.')
  })
}
async function exportCsv() {
  await guard(async () => {
    const text = await api('report_packs.export', { report: report.value, from_date: from.value, to_date: to.value })
    const link = document.createElement('a')
    link.href = URL.createObjectURL(new Blob([text], { type: 'text/csv' }))
    link.download = report.value + '.csv'
    link.click()
    URL.revokeObjectURL(link.href)
  })
}
onMounted(() =>
  guard(async () => {
    const res = await api('report_packs.catalogue')
    packs.value = res.packs
    saved.value = res.filters
    loaded.value = true
    if (packs.value.length) await choose(packs.value[0].key)
  }),
)
</script>
