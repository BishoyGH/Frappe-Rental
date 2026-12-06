<template>
  <div data-testid="payers-tab">
    <p class="mb-3 max-w-2xl text-ink-gray-6">
      <span aria-hidden="true">👥</span>
      {{ __('Share the bill between several payers, for example a company and the employee. Each payer gets their own invoice for their share.') }}
    </p>
    <div v-if="error" class="mb-3 rounded bg-red-50 p-2.5 text-red-700" data-testid="payers-error">{{ error }}</div>
    <div v-if="saved" class="mb-3 rounded bg-surface-green-2 p-2.5 text-ink-green-3" data-testid="payers-saved">{{ __('Saved') }}</div>
    <table class="mb-3 w-full max-w-3xl text-left text-sm" data-testid="payers-rows">
      <thead><tr class="border-b text-ink-gray-5"><th class="py-1.5 pr-3">{{ __('Payer') }}</th><th class="pr-3">{{ __('Share %') }}</th><th class="pr-3">{{ __('Their reference (PO)') }}</th><th></th></tr></thead>
      <tbody>
        <tr v-for="(r, i) in rows" :key="i" data-testid="payer-row">
          <td class="py-1 pr-3"><FormControl :aria-label="__('Payer')" v-model="r.customer" type="text" :disabled="!canEdit" data-testid="payer-customer" /></td>
          <td class="pr-3"><FormControl :aria-label="__('Share percent')" v-model="r.share_percent" type="number" :disabled="!canEdit" data-testid="payer-share" /></td>
          <td class="pr-3"><FormControl :aria-label="__('Payer reference')" v-model="r.reference" type="text" :disabled="!canEdit" data-testid="payer-ref" /></td>
          <td><Button v-if="canEdit" size="sm" :label="__('Remove')" @click="rows.splice(i, 1)" /></td>
        </tr>
      </tbody>
    </table>
    <div v-if="canEdit" class="flex items-center gap-2">
      <Button :label="__('Add payer')" data-testid="payer-add" @click="rows.push({ customer: '', share_percent: 0, reference: '' })" />
      <Button variant="solid" :label="__('Save payers')" :loading="busy" data-testid="payer-save" @click="save" />
      <span class="text-ink-gray-5" data-testid="payer-total">{{ __('Total {0}%', [total]) }}</span>
    </div>
    <p v-else class="text-sm text-ink-gray-5">{{ __('The booking has been invoiced, so the payers can no longer change.') }}</p>
    <h2 class="mb-2 mt-5 font-semibold">{{ __('Invoices') }}</h2>
    <p v-if="!invoices.length" class="text-ink-gray-5">{{ __('No invoices yet.') }}</p>
    <table v-else class="w-full max-w-3xl text-left text-sm" data-testid="payer-invoices">
      <thead><tr class="border-b text-ink-gray-5"><th class="py-1.5 pr-3">{{ __('Invoice') }}</th><th class="pr-3">{{ __('Payer') }}</th><th class="pr-3 text-end">{{ __('Total') }}</th><th class="pr-3 text-end">{{ __('Outstanding') }}</th></tr></thead>
      <tbody>
        <tr v-for="i in invoices" :key="i.name" class="border-b" data-testid="payer-invoice">
          <td class="py-1.5 pr-3">{{ i.name }}</td><td class="pr-3">{{ i.customer }}</td>
          <td class="pr-3 text-end tabular-nums">{{ fmtMoney(i.grand_total) }}</td><td class="pr-3 text-end tabular-nums">{{ fmtMoney(i.outstanding_amount) }}</td>
        </tr>
      </tbody>
    </table>
  </div>
</template>

<script setup>
import { Button, FormControl } from 'frappe-ui'
import { computed, onMounted, ref } from 'vue'
import { api } from '../lib/api'
import { fmtMoney } from '../lib/format'
import { __ } from '../lib/translate'

const props = defineProps({ name: { type: String, required: true } })
const rows = ref([])
const invoices = ref([])
const error = ref('')
const saved = ref(false)
const busy = ref(false)
const total = computed(() => rows.value.reduce((s, r) => s + Number(r.share_percent || 0), 0))
const canEdit = computed(() => !invoices.value.length)
const errText = (e) => e.messages?.[0] || e.message || __('Something went wrong')

async function load() {
  try {
    const out = await api('stay_changes.payer_invoices', { booking: props.name })
    rows.value = out.payers.map((p) => ({ ...p }))
    invoices.value = out.invoices
  } catch (e) {
    error.value = errText(e)
  }
}
async function save() {
  busy.value = true
  error.value = ''
  saved.value = false
  try {
    await api('stay_changes.set_payers', { booking: props.name, payers: JSON.stringify(rows.value) })
    saved.value = true
    await load()
  } catch (e) {
    error.value = errText(e)
  } finally {
    busy.value = false
  }
}
onMounted(load)
</script>
