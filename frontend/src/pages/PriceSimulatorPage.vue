<template>
  <PageHeader :title="__('Price simulator')" />
  <div class="min-w-0 flex-1 overflow-auto px-4 py-3" data-testid="price-sim">
    <form class="mb-3 flex flex-wrap items-end gap-2" @submit.prevent="run">
      <FormControl v-model="item" type="select" :label="__('Item')" :options="itemOptions" class="w-56" data-testid="ps-item" />
      <FormControl v-model="from" type="datetime-local" :label="__('From')" data-testid="ps-from" />
      <FormControl v-model="to" type="datetime-local" :label="__('To')" data-testid="ps-to" />
      <FormControl v-model="qty" type="number" :label="__('Qty')" min="1" class="w-20" data-testid="ps-qty" />
      <FormControl v-model="guests" type="number" :label="__('Guests')" min="1" class="w-20" />
      <FormControl v-model="coupon" type="text" :label="__('Coupon')" class="w-32" />
      <Button type="submit" variant="solid" :label="__('Simulate')" :loading="busy" :disabled="!item || !from || !to" data-testid="ps-run" />
    </form>
    <div v-if="error" class="mb-3 rounded bg-red-50 p-2.5 text-red-700" data-testid="ps-error">{{ error }}</div>
    <p v-if="!result && !error" class="text-ink-gray-5">{{ __('Pick an item and dates to see the price and the rules that applied. Nothing is saved.') }}</p>
    <div v-if="result" class="max-w-3xl" data-testid="ps-result">
      <table class="mb-3 w-full border-collapse">
        <thead>
          <tr>
            <th :class="th">{{ __('Line') }}</th>
            <th :class="th">{{ __('Rule that fired') }}</th>
            <th :class="[th, 'text-end']">{{ __('Units') }}</th>
            <th :class="[th, 'text-end']">{{ __('Rate') }}</th>
            <th :class="[th, 'text-end']">{{ __('Discount') }}</th>
            <th :class="[th, 'text-end']">{{ __('Amount') }}</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="(l, i) in result.lines" :key="i" data-testid="ps-line">
            <td :class="td">{{ l.rental_unit || l.rental_item }} <span v-if="l.qty > 1" class="text-ink-gray-5">× {{ l.qty }}</span></td>
            <td :class="td">{{ l.applied_rule || '-' }}</td>
            <td :class="[td, 'text-end tabular-nums']">{{ l.units }} {{ l.time_unit }}</td>
            <td :class="[td, 'text-end tabular-nums']">{{ fmtMoney(l.rate) }}</td>
            <td :class="[td, 'text-end tabular-nums']">{{ fmtMoney(l.discount_amount) }}</td>
            <td :class="[td, 'text-end tabular-nums']">{{ fmtMoney(l.amount) }}</td>
          </tr>
          <tr v-for="c in result.charges" :key="c.charge" data-testid="ps-charge">
            <td :class="td" colspan="5">{{ c.charge }}</td>
            <td :class="[td, 'text-end tabular-nums']">{{ fmtMoney(c.amount) }}</td>
          </tr>
        </tbody>
      </table>
      <dl class="ms-auto w-64 text-sm">
        <div class="flex justify-between py-0.5"><dt>{{ __('Net total') }}</dt><dd class="tabular-nums">{{ fmtMoney(result.net_total) }}</dd></div>
        <div class="flex justify-between py-0.5"><dt>{{ __('Taxes') }}</dt><dd class="tabular-nums">{{ fmtMoney(result.total_taxes) }}</dd></div>
        <div class="flex justify-between border-t py-1 font-semibold" data-testid="ps-total"><dt>{{ __('Grand total') }}</dt><dd class="tabular-nums">{{ fmtMoney(result.grand_total) }} {{ result.currency }}</dd></div>
        <div v-if="result.deposit_required" class="flex justify-between py-0.5 text-ink-gray-6"><dt>{{ __('Deposit') }}</dt><dd class="tabular-nums">{{ fmtMoney(result.deposit_required) }}</dd></div>
      </dl>
    </div>
  </div>
</template>

<script setup>
import { Button, FormControl } from 'frappe-ui'
import { computed, onMounted, ref } from 'vue'
import PageHeader from '../components/PageHeader.vue'
import { api } from '../lib/api'
import { fmtMoney } from '../lib/format'
import { __ } from '../lib/translate'

const th = 'bg-surface-gray-1 px-2.5 py-1.5 text-start text-sm font-medium text-ink-gray-5'
const td = 'border-b px-2.5 py-2 text-ink-gray-7'
const item = ref('')
const items = ref([])
const from = ref('')
const to = ref('')
const qty = ref(1)
const guests = ref(1)
const coupon = ref('')
const result = ref(null)
const error = ref('')
const busy = ref(false)

const itemOptions = computed(() => [
  { label: __('Choose an item'), value: '' },
  ...items.value.map((i) => ({ label: i.item_name || i.name, value: i.name })),
])

async function run() {
  busy.value = true
  error.value = ''
  result.value = null
  try {
    result.value = await api('pricing.quote', {
      items: JSON.stringify([{ rental_item: item.value, qty: Number(qty.value) || 1 }]),
      from_datetime: from.value.replace('T', ' '),
      to_datetime: to.value.replace('T', ' '),
      coupon: coupon.value || undefined,
      guests: Number(guests.value) || undefined,
    })
  } catch (e) {
    error.value = e.messages?.[0] || e.message
  } finally {
    busy.value = false
  }
}

onMounted(async () => {
  try {
    items.value = (await api('setup.get_records', { doctype: 'Rental Item', page_length: 200 })).rows
  } catch {
    /* the picker stays empty */
  }
})
</script>
