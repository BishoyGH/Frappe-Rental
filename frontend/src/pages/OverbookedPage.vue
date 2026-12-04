<template>
  <PageHeader :title="__('Overbooked')" />
  <div class="min-w-0 flex-1 overflow-auto px-4 py-3" data-testid="overbooked-page">
    <div class="mb-3 flex items-end gap-2">
      <FormControl v-model="days" type="number" :label="__('Look ahead (days)')" data-testid="ob-days" />
      <Button :label="__('Refresh')" @click="load" />
    </div>
    <div v-if="error" class="mb-3 rounded bg-red-50 p-2.5 text-red-700" data-testid="ob-error">{{ error }}</div>
    <p v-if="loaded && !rows.length" class="text-ink-gray-5" data-testid="ob-empty">{{ __('Nothing is overbooked.') }}</p>
    <section v-for="r in rows" :key="r.unit" class="mb-3 max-w-4xl rounded border p-3" data-testid="ob-unit">
      <div class="font-medium">{{ r.unit }} <span class="text-ink-gray-5">· {{ __('Stock {0}, booked {1}, over by {2}', [r.quantity, r.peak, r.excess]) }}</span></div>
      <table class="mt-2 w-full border-collapse">
        <thead><tr><th v-for="h in ['Booking', 'From', 'To', 'Qty', 'Could move to']" :key="h" :class="th">{{ __(h) }}</th></tr></thead>
        <tbody>
          <tr v-for="b in r.bookings" :key="b.booking" data-testid="ob-booking">
            <td :class="td"><router-link :to="{ name: 'BookingDetail', params: { name: b.booking } }" class="text-ink-blue-3 hover:underline">{{ b.booking }}</router-link></td>
            <td :class="td">{{ fmtDate(b.from, true) }}</td><td :class="td">{{ b.to ? fmtDate(b.to, true) : '-' }}</td><td :class="td">{{ b.qty }}</td>
            <td :class="td">{{ b.alternatives.join(', ') || __('No free unit') }}</td>
          </tr>
        </tbody>
      </table>
    </section>
  </div>
</template>

<script setup>
import { Button, FormControl } from 'frappe-ui'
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
async function load() {
  error.value = ''
  try {
    rows.value = await api('overbooking.overbooked', { days: Number(days.value) || 30 })
  } catch (e) {
    error.value = e.messages?.[0] || e.message
  }
  loaded.value = true
}
onMounted(load)
</script>
