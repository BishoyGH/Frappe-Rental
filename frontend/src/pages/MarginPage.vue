<template>
  <PageHeader :title="__('Margin per unit')" />
  <div class="min-w-0 flex-1 overflow-auto px-4 py-3" data-testid="margin">
    <div class="mb-3 flex flex-wrap items-end gap-2">
      <FormControl v-model="from" type="date" :label="__('From')" data-testid="mg-from" />
      <FormControl v-model="to" type="date" :label="__('To')" data-testid="mg-to" />
      <Button :label="__('Show')" variant="solid" data-testid="mg-show" @click="load" />
    </div>
    <div v-if="error" class="mb-3 rounded bg-red-50 p-2.5 text-red-700" data-testid="mg-error">{{ error }}</div>
    <p v-if="loaded && !rows.length" class="text-ink-gray-5" data-testid="mg-empty">{{ __('No revenue or costs in this period') }}</p>
    <table v-if="rows.length" class="w-full min-w-[640px] max-w-4xl border-collapse">
      <thead>
        <tr>
          <th :class="th">{{ __('Unit') }}</th>
          <th v-for="h in cols" :key="h" :class="[th, 'text-end']">{{ __(h) }}</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="r in rows" :key="r.rental_unit" data-testid="mg-row">
          <td :class="td">{{ r.rental_unit }}</td>
          <td :class="[td, 'text-end tabular-nums']">{{ fmtMoney(r.revenue) }}</td>
          <td :class="[td, 'text-end tabular-nums']">{{ fmtMoney(r.cleaning) }}</td>
          <td :class="[td, 'text-end tabular-nums']">{{ fmtMoney(r.maintenance) }}</td>
          <td :class="[td, 'text-end tabular-nums']">{{ fmtMoney(r.damage) }}</td>
          <td :class="[td, 'text-end tabular-nums font-medium', r.margin < 0 && 'text-red-600']">{{ fmtMoney(r.margin) }}</td>
          <td :class="[td, 'text-end tabular-nums']">{{ r.margin_pct == null ? '-' : `${r.margin_pct}%` }}</td>
        </tr>
      </tbody>
      <tfoot>
        <tr data-testid="mg-total">
          <td :class="[td, 'font-semibold']">{{ __('Total') }}</td>
          <td v-for="k in keys" :key="k" :class="[td, 'text-end tabular-nums font-semibold']">{{ fmtMoney(total(k)) }}</td>
          <td :class="td" />
        </tr>
      </tfoot>
    </table>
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
const cols = ['Revenue', 'Cleaning', 'Maintenance', 'Damage', 'Margin', 'Margin %']
const keys = ['revenue', 'cleaning', 'maintenance', 'damage', 'margin']
const iso = (d) => d.toISOString().slice(0, 10)
const today = new Date()
const from = ref(iso(new Date(today.getFullYear(), today.getMonth(), 1)))
const to = ref(iso(today))
const rows = ref([])
const loaded = ref(false)
const error = ref('')

const total = (k) => rows.value.reduce((s, r) => s + (r[k] || 0), 0)

async function load() {
  error.value = ''
  try {
    rows.value = await api('analytics.margin', { from_date: from.value, to_date: to.value })
    loaded.value = true
  } catch (e) {
    error.value = e.messages?.[0] || e.message
  }
}
onMounted(load)
</script>
