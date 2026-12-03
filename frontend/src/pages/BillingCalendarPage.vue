<template>
  <PageHeader :title="__('Billing calendar')" />
  <div class="min-w-0 flex-1 overflow-auto px-4 py-3" data-testid="billing-calendar">
    <div class="mb-3 flex flex-wrap items-end gap-2">
      <FormControl v-model="from" type="date" :label="__('From')" data-testid="bc-from" />
      <FormControl v-model="to" type="date" :label="__('To')" data-testid="bc-to" />
      <Button :label="__('Show')" variant="solid" data-testid="bc-show" @click="load" />
      <span v-if="data" class="ms-auto font-semibold" data-testid="bc-total">{{ __('Total') }}: {{ fmtMoney(data.total) }}</span>
    </div>
    <div v-if="error" class="mb-3 rounded bg-red-50 p-2.5 text-red-700" data-testid="bc-error">{{ error }}</div>
    <p v-if="data && !data.days.length" class="text-ink-gray-5" data-testid="bc-empty">{{ __('No invoices planned in this range') }}</p>
    <section v-for="d in data?.days || []" :key="d.date" class="mb-3 rounded border" data-testid="bc-day">
      <h2 class="flex justify-between border-b bg-surface-gray-1 px-3 py-1.5 font-semibold">
        <span>{{ fmtDate(d.date) }}</span>
        <span>{{ fmtMoney(d.total) }}</span>
      </h2>
      <div v-for="(i, n) in d.invoices" :key="n" class="flex items-center gap-3 px-3 py-1.5" data-testid="bc-row">
        <router-link :to="{ name: 'BookingDetail', params: { name: i.booking } }" class="text-ink-blue-3">{{ i.booking }}</router-link>
        <span class="text-ink-gray-6">{{ i.customer }}</span>
        <span class="text-sm text-ink-gray-5">{{ fmtDate(i.period_from) }} – {{ fmtDate(i.period_to) }}</span>
        <span class="ms-auto">{{ fmtMoney(i.amount) }}</span>
      </div>
    </section>

    <section class="mt-6 rounded border p-3" data-testid="bc-holiday">
      <h2 class="mb-2 font-semibold">{{ __('Billing holiday') }}</h2>
      <p class="mb-2 text-sm text-ink-gray-5">{{ __('Skip planned invoices of a booking for a date range, or put them back.') }}</p>
      <div class="flex flex-wrap items-end gap-2">
        <FormControl v-model="hBooking" :label="__('Booking')" data-testid="bh-booking" />
        <FormControl v-model="hFrom" type="date" :label="__('From')" data-testid="bh-from" />
        <FormControl v-model="hTo" type="date" :label="__('To')" data-testid="bh-to" />
        <Button :label="__('Pause')" data-testid="bh-pause" @click="holiday('pause')" />
        <Button :label="__('Resume')" data-testid="bh-resume" @click="holiday('resume')" />
      </div>
      <p v-if="message" class="mt-2 text-ink-green-3" data-testid="bh-message">{{ message }}</p>
    </section>
  </div>
</template>

<script setup>
import { Button, FormControl } from 'frappe-ui'
import { onMounted, ref } from 'vue'
import PageHeader from '../components/PageHeader.vue'
import { api } from '../lib/api'
import { fmtDate, fmtMoney } from '../lib/format'
import { __ } from '../lib/translate'

const from = ref('')
const to = ref('')
const data = ref(null)
const error = ref('')
const hBooking = ref('')
const hFrom = ref('')
const hTo = ref('')
const message = ref('')

async function load() {
  error.value = ''
  try {
    data.value = await api('statement.upcoming', { from_date: from.value || undefined, to_date: to.value || undefined })
    from.value = data.value.from
    to.value = data.value.to
  } catch (e) {
    error.value = e.message
  }
}
async function holiday(kind) {
  error.value = ''
  message.value = ''
  try {
    const r = await api(`billing_holiday.${kind}`, { booking: hBooking.value, from_date: hFrom.value, to_date: hTo.value })
    message.value = kind === 'pause' ? __('{0} invoices paused', [r.paused]) : __('{0} invoices resumed', [r.resumed])
    await load()
  } catch (e) {
    error.value = e.message
  }
}
onMounted(load)
</script>
