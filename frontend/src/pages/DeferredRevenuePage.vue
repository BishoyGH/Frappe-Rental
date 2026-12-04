<template>
  <PageHeader :title="__('Deferred revenue')" />
  <div class="min-w-0 flex-1 overflow-auto px-4 py-3" data-testid="deferred-revenue">
    <p class="mb-3 max-w-3xl text-ink-gray-6">{{ __('Long stays are earned night by night. This shows how much of each confirmed stay is already earned and how much is still deferred.') }}</p>
    <div class="mb-3 flex flex-wrap items-end gap-2">
      <FormControl v-model="asOf" type="date" :label="__('As of')" data-testid="dr-date" />
      <FormControl v-model="minDays" type="number" :label="__('Stays of at least (nights)')" data-testid="dr-min" />
      <Button :label="__('Show')" data-testid="dr-show" @click="load" />
    </div>
    <div v-if="error" class="mb-3 rounded bg-red-50 p-2.5 text-red-700" data-testid="dr-error">{{ error }}</div>
    <div v-if="rep" class="mb-3 flex gap-6" data-testid="dr-totals">
      <div><div class="text-sm text-ink-gray-5">{{ __('Recognised') }}</div><div class="text-xl font-semibold" data-testid="dr-rec">{{ fmtMoney(rep.recognised) }}</div></div>
      <div><div class="text-sm text-ink-gray-5">{{ __('Deferred') }}</div><div class="text-xl font-semibold" data-testid="dr-def">{{ fmtMoney(rep.deferred) }}</div></div>
    </div>
    <p v-if="rep && !rep.bookings.length" class="text-ink-gray-5" data-testid="dr-empty">{{ __('No long stays in progress.') }}</p>
    <table v-if="rep && rep.bookings.length" class="w-full max-w-4xl border-collapse">
      <thead><tr><th v-for="h in ['Booking', 'Customer', 'Nights', 'Net total', 'Recognised', 'Deferred', '']" :key="h" :class="th">{{ __(h) }}</th></tr></thead>
      <tbody>
        <tr v-for="b in rep.bookings" :key="b.booking" data-testid="dr-row">
          <td :class="td">{{ b.booking }}</td><td :class="td">{{ b.customer }}</td><td :class="td">{{ b.nights }}</td>
          <td :class="td">{{ fmtMoney(b.net_total) }}</td><td :class="td">{{ fmtMoney(b.recognised) }}</td><td :class="td">{{ fmtMoney(b.deferred) }}</td>
          <td :class="td"><Button size="sm" :label="__('Schedule')" data-testid="dr-open" @click="open(b.booking)" /></td>
        </tr>
      </tbody>
    </table>
    <div v-if="sched" class="mt-4 max-w-md rounded border p-3" data-testid="dr-schedule">
      <h3 class="mb-1 font-semibold">{{ sched.booking }}</h3>
      <div v-for="m in sched.months" :key="m.month" class="flex justify-between border-b py-1" data-testid="dr-month"><span>{{ m.month }} · {{ m.days }} {{ __('nights') }}</span><span>{{ fmtMoney(m.amount) }}</span></div>
    </div>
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
const asOf = ref('')
const minDays = ref(28)
const rep = ref(null)
const sched = ref(null)
const error = ref('')
const errText = (e) => e.messages?.[0] || e.message || __('Something went wrong')
async function load() {
  error.value = ''
  sched.value = null
  try {
    rep.value = await api('blocks.deferred_revenue', { as_of: asOf.value || undefined, min_days: minDays.value })
  } catch (e) {
    error.value = errText(e)
  }
}
async function open(booking) {
  try {
    sched.value = await api('blocks.revenue_schedule', { booking })
  } catch (e) {
    error.value = errText(e)
  }
}
onMounted(load)
</script>
