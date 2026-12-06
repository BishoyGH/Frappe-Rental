<template>
  <div data-testid="parts-tab">
    <p class="mb-3 max-w-2xl text-ink-gray-6">
      <span aria-hidden="true">🔧</span>
      {{ __('Parts used on visits for this booking. When a part is issued it leaves stock and is added to the next invoice.') }}
    </p>
    <div v-if="error" class="mb-3 rounded bg-red-50 p-2.5 text-red-700" data-testid="parts-error">{{ error }}</div>
    <p v-if="loaded && !rows.length" class="mb-3 text-ink-gray-5" data-testid="parts-empty">{{ __('No parts used yet.') }}</p>
    <table v-if="rows.length" class="mb-4 w-full max-w-3xl text-left text-sm" data-testid="parts-rows">
      <thead><tr class="border-b text-ink-gray-5"><th class="py-1.5 pr-3">{{ __('Part') }}</th><th class="pr-3 text-end">{{ __('Quantity') }}</th><th class="pr-3 text-end">{{ __('Rate') }}</th><th class="pr-3">{{ __('Date') }}</th><th class="pr-3">{{ __('Status') }}</th><th></th></tr></thead>
      <tbody>
        <tr v-for="p in rows" :key="p.name" class="border-b" data-testid="part-row">
          <td class="py-1.5 pr-3">{{ p.item_code }}</td><td class="pr-3 text-end">{{ p.qty }}</td>
          <td class="pr-3 text-end tabular-nums">{{ fmtMoney(p.rate) }}</td><td class="pr-3">{{ fmtDate(p.visit_date) }}</td>
          <td class="pr-3"><Badge :label="__(p.status)" :theme="p.status === 'Issued' ? 'green' : 'gray'" /></td>
          <td><Button v-if="p.status === 'Pending'" size="sm" :label="__('Issue now')" data-testid="part-issue" @click="issue(p)" /></td>
        </tr>
      </tbody>
    </table>
    <div class="flex flex-wrap items-end gap-2" data-testid="part-form">
      <FormControl v-model="form.item_code" type="text" :label="__('Part')" data-testid="part-item" />
      <FormControl v-model="form.qty" type="number" :label="__('Quantity')" class="w-24" data-testid="part-qty" />
      <FormControl v-model="form.warehouse" type="text" :label="__('Warehouse')" data-testid="part-warehouse" />
      <Button variant="solid" :label="__('Add part')" :loading="busy" :disabled="!form.item_code" data-testid="part-add" @click="add" />
    </div>
  </div>
</template>

<script setup>
import { Badge, Button, FormControl } from 'frappe-ui'
import { onMounted, reactive, ref } from 'vue'
import { api } from '../lib/api'
import { fmtDate, fmtMoney } from '../lib/format'
import { __ } from '../lib/translate'

const props = defineProps({ name: { type: String, required: true } })
const rows = ref([])
const loaded = ref(false)
const error = ref('')
const busy = ref(false)
const form = reactive({ item_code: '', qty: 1, warehouse: '' })
const errText = (e) => e.messages?.[0] || e.message || __('Something went wrong')

async function load() {
  try {
    rows.value = await api('timesheets.booking_parts', { booking: props.name })
  } catch (e) {
    error.value = errText(e)
  }
  loaded.value = true
}
async function add() {
  busy.value = true
  error.value = ''
  try {
    await api('timesheets.add_part', { booking: props.name, item_code: form.item_code, qty: Number(form.qty) || 1, warehouse: form.warehouse || undefined })
    form.item_code = ''
    await load()
  } catch (e) {
    error.value = errText(e)
  } finally {
    busy.value = false
  }
}
async function issue(p) {
  error.value = ''
  try {
    await api('timesheets.issue_part', { name: p.name })
    await load()
  } catch (e) {
    error.value = errText(e)
  }
}
onMounted(load)
</script>
