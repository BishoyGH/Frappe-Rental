<template>
  <PageHeader :title="__('Contract profit')" />
  <div class="min-w-0 flex-1 overflow-auto px-4 py-3" data-testid="contract-profit">
    <p class="mb-3 max-w-3xl text-ink-gray-6">{{ __('What each contract earned, less the parts and the wages it used. Revenue is invoiced; parts are stock issued and cleaning supplies; wages are guard shifts worked.') }}</p>
    <div class="mb-3 flex flex-wrap items-end gap-2">
      <FormControl v-model="from" type="date" :label="__('From')" data-testid="cp-from" />
      <FormControl v-model="to" type="date" :label="__('To')" data-testid="cp-to" />
      <Button :label="__('Show')" variant="solid" data-testid="cp-show" @click="load" />
    </div>
    <div v-if="error" class="mb-3 rounded bg-red-50 p-2.5 text-red-700" data-testid="cp-error">{{ error }}</div>
    <p v-if="loaded && !rows.length" class="text-ink-gray-5" data-testid="cp-empty">{{ __('No revenue or costs in this period') }}</p>
    <table v-if="rows.length" class="w-full min-w-[640px] max-w-4xl border-collapse">
      <thead>
        <tr>
          <th :class="th">{{ __('Contract') }}</th>
          <th v-for="h in cols" :key="h" :class="[th, 'text-end']">{{ __(h) }}</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="r in rows" :key="r.contract" class="cursor-pointer hover:bg-surface-gray-1" role="button" tabindex="0" data-testid="cp-row" @click="pick(r)" @keydown.enter="pick(r)">
          <td :class="td">{{ r.contract }}<span class="block text-sm text-ink-gray-5">{{ r.customer }}</span></td>
          <td :class="[td, 'text-end tabular-nums']">{{ fmtMoney(r.revenue) }}</td>
          <td :class="[td, 'text-end tabular-nums']">{{ fmtMoney(r.parts) }}</td>
          <td :class="[td, 'text-end tabular-nums']">{{ fmtMoney(r.wages) }}</td>
          <td :class="[td, 'text-end tabular-nums font-medium', r.margin < 0 && 'text-red-600']">{{ fmtMoney(r.margin) }}</td>
          <td :class="[td, 'text-end tabular-nums']">{{ r.margin_pct == null ? '-' : `${r.margin_pct}%` }}</td>
        </tr>
      </tbody>
    </table>
    <section v-if="chosen" class="mt-5 max-w-4xl" data-testid="cp-trend">
      <h2 class="mb-2 font-semibold">{{ __('Month by month') }}: {{ chosen.contract }}</h2>
      <div v-for="t in chosen.trend" :key="t.month" class="flex items-center gap-3 border-b py-1.5" data-testid="cp-month">
        <span class="w-20 tabular-nums">{{ t.month }}</span>
        <div class="h-3 flex-1 overflow-hidden rounded bg-surface-gray-2" role="img" :aria-label="`${t.month} ${fmtMoney(t.margin)}`">
          <div class="h-3" :class="t.margin < 0 ? 'bg-red-500' : 'bg-green-600'" :style="{ width: width(t) + '%' }" />
        </div>
        <span class="w-28 text-end tabular-nums" :class="t.margin < 0 && 'text-red-600'">{{ fmtMoney(t.margin) }}</span>
      </div>
    </section>
  </div>
</template>

<script setup>
import { Button, FormControl } from 'frappe-ui'
import { onMounted, ref } from 'vue'
import PageHeader from '../components/PageHeader.vue'
import { api } from '../lib/api'
import { fmtMoney } from '../lib/format'
import { __ } from '../lib/translate'

const th = 'bg-surface-gray-1 px-2.5 py-1.5 text-start text-sm font-medium text-ink-gray-5'
const td = 'border-b px-2.5 py-2 text-ink-gray-7'
const cols = ['Revenue', 'Parts', 'Wages', 'Margin', 'Margin %']
const iso = (d) => d.toISOString().slice(0, 10)
const today = new Date()
const from = ref(iso(new Date(today.getFullYear(), 0, 1)))
const to = ref(iso(today))
const rows = ref([])
const chosen = ref(null)
const loaded = ref(false)
const error = ref('')
const errText = (e) => e.messages?.[0] || e.message || __('Something went wrong')

const width = (t) => {
  const top = Math.max(...chosen.value.trend.map((x) => Math.abs(x.margin)), 1)
  return Math.max(2, (Math.abs(t.margin) / top) * 100)
}
const pick = (r) => (chosen.value = r)

async function load() {
  error.value = ''
  chosen.value = null
  try {
    rows.value = await api('analytics.contract_profitability', { from_date: from.value, to_date: to.value })
    chosen.value = rows.value[0] || null
    loaded.value = true
  } catch (e) {
    error.value = errText(e)
  }
}
onMounted(load)
</script>
