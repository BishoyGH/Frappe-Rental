<template>
  <PageHeader :title="__('Activity feed')" />
  <div class="min-w-0 flex-1 overflow-auto px-4 py-3" data-testid="activity-feed">
    <div class="mb-3 flex flex-wrap items-end gap-2">
      <FormControl v-model="event" type="text" :label="__('Event')" :placeholder="__('e.g. booking_confirmed')" data-testid="af-event" @keyup.enter="load" />
      <FormControl v-model="customer" type="text" :label="__('Customer')" data-testid="af-customer" @keyup.enter="load" />
      <FormControl v-model="days" type="select" :label="__('Period')" :options="dayOptions" data-testid="af-days" @update:model-value="load" />
      <Button :label="__('Apply')" data-testid="af-apply" @click="load" />
    </div>
    <div v-if="error" class="mb-3 rounded bg-red-50 p-2.5 text-red-700" data-testid="af-error">{{ error }}</div>
    <p v-if="loaded && !rows.length" class="text-ink-gray-5" data-testid="af-empty">{{ __('Nothing happened in this period.') }}</p>
    <ul v-if="rows.length" class="max-w-4xl divide-y rounded border">
      <li v-for="r in rows" :key="r.name" class="flex flex-wrap items-center gap-3 px-3 py-2" data-testid="af-row">
        <span class="w-40 text-ink-gray-5">{{ fmtDate(r.creation, true) }}</span>
        <span class="rounded bg-gray-100 px-1.5 py-0.5 text-xs">{{ label(r.event) }}</span>
        <span class="flex-1 text-ink-gray-7">{{ r.reference_doctype }} {{ r.reference_name }}</span>
        <span v-if="r.customer" class="text-ink-gray-5">{{ r.customer }}</span>
      </li>
    </ul>
  </div>
</template>

<script setup>
import { Button, FormControl } from 'frappe-ui'
import { onMounted, ref } from 'vue'
import PageHeader from '../components/PageHeader.vue'
import { api } from '../lib/api'
import { fmtDate } from '../lib/format'
import { __ } from '../lib/translate'

const event = ref('')
const customer = ref('')
const days = ref(7)
const rows = ref([])
const loaded = ref(false)
const error = ref('')
const dayOptions = [1, 7, 30, 90].map((d) => ({ label: __('Last {0} days', [d]), value: d }))
const label = (e) => (e || '').replace(/_/g, ' ')

async function load() {
  error.value = ''
  const params = { days: Number(days.value) }
  if (event.value.trim()) params.event = event.value.trim()
  if (customer.value.trim()) params.customer = customer.value.trim()
  try {
    rows.value = await api('staff_views.activity_feed', params)
    loaded.value = true
  } catch (e) {
    error.value = e.messages?.[0] || e.message
  }
}
onMounted(load)
</script>
