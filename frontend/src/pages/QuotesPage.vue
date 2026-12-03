<template>
  <PageHeader :title="__('Quotes')">
    <Button variant="solid" :label="__('New quote')" data-testid="q-new" @click="creating = !creating" />
  </PageHeader>
  <div class="min-w-0 flex-1 overflow-auto px-4 py-3" data-testid="quotes">
    <div v-if="creating" class="mb-4 max-w-3xl rounded border p-3" data-testid="q-form">
      <div class="grid gap-3 md:grid-cols-2">
        <LinkPicker v-model="form.customer" doctype="Customer" :placeholder="__('Customer')" data-testid="q-customer" />
        <LinkPicker v-model="form.rental_item" doctype="Rental Item" :placeholder="__('Item')" data-testid="q-item" />
        <FormControl v-model="form.from_datetime" type="datetime-local" :label="__('From')" data-testid="q-from" />
        <FormControl v-model="form.to_datetime" type="datetime-local" :label="__('To')" data-testid="q-to" />
        <FormControl v-model="form.qty" type="number" :label="__('Quantity')" data-testid="q-qty" />
        <FormControl v-model="form.valid_days" type="number" :label="__('Valid for (days)')" data-testid="q-days" />
      </div>
      <FormControl v-model="form.note" type="text" class="mt-3" :label="__('Note')" data-testid="q-note" />
      <div class="mt-3 flex gap-2">
        <Button variant="solid" :label="__('Create quote')" :loading="busy" data-testid="q-create" @click="create" />
        <Button :label="__('Cancel')" @click="creating = false" />
      </div>
    </div>
    <div class="mb-3 flex items-end gap-2">
      <FormControl v-model="status" type="select" :options="statusOptions" :label="__('Status')" data-testid="q-status" @update:model-value="load" />
    </div>
    <div v-if="error" class="mb-3 rounded bg-red-50 p-2.5 text-red-700" data-testid="q-error">{{ error }}</div>
    <p v-if="loaded && !rows.length" class="text-ink-gray-5" data-testid="q-empty">{{ __('No quotes yet. A quote holds the dates for the customer until it expires.') }}</p>
    <table v-if="rows.length" class="w-full text-left text-sm">
      <thead>
        <tr class="border-b text-ink-gray-5">
          <th class="py-1.5 pr-3">{{ __('Quote') }}</th>
          <th class="pr-3">{{ __('Customer') }}</th>
          <th class="pr-3">{{ __('Item') }}</th>
          <th class="pr-3">{{ __('Dates') }}</th>
          <th class="pr-3 text-end">{{ __('Total') }}</th>
          <th class="pr-3">{{ __('Valid until') }}</th>
          <th class="pr-3">{{ __('Status') }}</th>
          <th></th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="r in visible" :key="r.name" class="border-b" data-testid="q-row">
          <td class="py-1.5 pr-3">{{ r.name }}</td>
          <td class="pr-3">{{ r.customer }}</td>
          <td class="pr-3">{{ r.rental_item }}</td>
          <td class="pr-3">{{ fmtDate(r.from_datetime, true) }} → {{ fmtDate(r.to_datetime, true) }}</td>
          <td class="pr-3 text-end">{{ r.total ? fmtMoney(r.total) : '-' }}</td>
          <td class="pr-3">{{ r.valid_until ? fmtDate(r.valid_until) : '-' }}</td>
          <td class="pr-3"><Badge :label="__(r.status)" :theme="theme(r.status)" /></td>
          <td class="whitespace-nowrap">
            <Button v-if="r.status === 'Draft'" size="sm" :label="__('Send')" data-testid="q-send" @click="act('send_quote', r)" />
            <template v-if="r.status === 'Sent'">
              <Button size="sm" variant="solid" :label="__('Accept')" data-testid="q-accept" @click="act('accept_quote', r)" />
              <Button size="sm" class="ms-1" :label="__('Decline')" data-testid="q-decline" @click="decline(r)" />
            </template>
            <router-link v-if="r.booking" :to="`/bookings/${r.booking}`" class="ms-2 text-ink-blue-3 hover:underline">{{ r.booking }}</router-link>
          </td>
        </tr>
      </tbody>
    </table>
  </div>
</template>

<script setup>
import { Badge, Button, FormControl } from 'frappe-ui'
import { computed, onMounted, reactive, ref } from 'vue'
import LinkPicker from '../components/LinkPicker.vue'
import PageHeader from '../components/PageHeader.vue'
import { api } from '../lib/api'
import { fmtDate, fmtMoney, fromInput } from '../lib/format'
import { undoable } from '../lib/undo'
import { __ } from '../lib/translate'

const rows = ref([])
const hidden = ref([]) // rows waiting for their Undo window to pass (F103)
const visible = computed(() => rows.value.filter((r) => !hidden.value.includes(r.name)))
const loaded = ref(false)
const error = ref('')
const busy = ref(false)
const creating = ref(false)
const status = ref('')
const form = reactive({ customer: '', rental_item: '', from_datetime: '', to_datetime: '', qty: 1, valid_days: 7, note: '' })
const statusOptions = ['', 'Draft', 'Sent', 'Converted', 'Declined', 'Expired'].map((v) => ({ label: v ? __(v) : __('All'), value: v }))
const theme = (s) => ({ Draft: 'gray', Sent: 'blue', Converted: 'green', Declined: 'red', Expired: 'orange' })[s] || 'gray'
const errText = (e) => e.messages?.[0] || e.message || __('Something went wrong')

async function load() {
  try {
    rows.value = await api('quote.listing', { status: status.value || undefined })
  } catch (e) {
    error.value = errText(e)
  }
  loaded.value = true
}
async function create() {
  busy.value = true
  error.value = ''
  try {
    await api('quote.create_quote', { ...form, from_datetime: fromInput(form.from_datetime), to_datetime: fromInput(form.to_datetime) })
    creating.value = false
    await load()
  } catch (e) {
    error.value = errText(e)
  } finally {
    busy.value = false
  }
}
async function act(method, r) {
  error.value = ''
  try {
    await api(`quote.${method}`, { quote: r.name })
  } catch (e) {
    error.value = errText(e)
  }
  await load()
}
function decline(r) {
  hidden.value = [...hidden.value, r.name]
  undoable(
    __('Quote declined'),
    async () => {
      await act('decline_quote', r)
      hidden.value = hidden.value.filter((n) => n !== r.name)
    },
    { onUndo: () => (hidden.value = hidden.value.filter((n) => n !== r.name)) },
  )
}
onMounted(load)
</script>
