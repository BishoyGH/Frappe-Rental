<template>
  <PageHeader :title="__('Write off small balances')" />
  <div class="min-w-0 flex-1 overflow-auto px-4 py-3" data-testid="write-off">
    <div class="mb-3 flex flex-wrap items-end gap-2">
      <FormControl v-model="max" type="number" :label="__('Largest balance to write off')" data-testid="wo-max" />
      <Button :label="__('Find invoices')" data-testid="wo-find" @click="load" />
    </div>
    <div v-if="error" class="mb-3 rounded bg-red-50 p-2.5 text-red-700" data-testid="wo-error">{{ error }}</div>
    <div v-if="result" class="mb-3 rounded bg-green-50 p-2.5 text-green-700" data-testid="wo-result">
      {{ __('{0} written off, {1} skipped', [result.written_off?.length ?? result.done?.length ?? 0, result.skipped?.length ?? 0]) }}
    </div>
    <p v-if="loaded && !rows.length" class="text-ink-gray-5" data-testid="wo-empty">
      {{ __('No small balances to write off. Set the limit in Rental Settings.') }}
    </p>
    <table v-if="rows.length" class="w-full text-left text-sm">
      <thead>
        <tr class="border-b text-ink-gray-5">
          <th class="w-8 py-1.5"><input v-model="all" type="checkbox" :aria-label="__('Select all')" @change="toggle" /></th>
          <th class="pr-3">{{ __('Invoice') }}</th>
          <th class="pr-3">{{ __('Customer') }}</th>
          <th class="pr-3">{{ __('Date') }}</th>
          <th class="pr-3 text-end">{{ __('Total') }}</th>
          <th class="text-end">{{ __('Balance') }}</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="r in rows" :key="r.name" class="border-b" data-testid="wo-row">
          <td class="py-1.5"><input v-model="picked" type="checkbox" :value="r.name" :aria-label="r.name" /></td>
          <td class="pr-3">{{ r.name }}</td>
          <td class="pr-3">{{ r.customer }}</td>
          <td class="pr-3">{{ fmtDate(r.posting_date) }}</td>
          <td class="pr-3 text-end">{{ fmtMoney(r.grand_total) }}</td>
          <td class="text-end">{{ fmtMoney(r.outstanding_amount) }}</td>
        </tr>
      </tbody>
    </table>
    <div v-if="rows.length" class="mt-3 flex items-center gap-3">
      <Button :label="__('Write off selected')" variant="solid" :disabled="!picked.length" data-testid="wo-go" @click="go" />
      <span class="text-ink-gray-5" data-testid="wo-sum">{{ __('Selected total') }}: {{ fmtMoney(sum) }}</span>
    </div>
  </div>
</template>

<script setup>
import { Button, FormControl } from 'frappe-ui'
import { computed, onMounted, ref } from 'vue'
import PageHeader from '../components/PageHeader.vue'
import { api } from '../lib/api'
import { fmtDate, fmtMoney } from '../lib/format'
import { __ } from '../lib/translate'

const max = ref('')
const rows = ref([])
const picked = ref([])
const all = ref(false)
const loaded = ref(false)
const error = ref('')
const result = ref(null)
const sum = computed(() => rows.value.filter((r) => picked.value.includes(r.name)).reduce((s, r) => s + r.outstanding_amount, 0))

const toggle = () => (picked.value = all.value ? rows.value.map((r) => r.name) : [])
async function load() {
  error.value = ''
  try {
    rows.value = await api('write_off.candidates', { max_amount: max.value || undefined })
    picked.value = []
    all.value = false
  } catch (e) {
    error.value = e.message
  }
  loaded.value = true
}
async function go() {
  error.value = ''
  try {
    result.value = await api('write_off.write_off_invoices', { invoices: picked.value, max_amount: max.value || undefined })
    await load()
  } catch (e) {
    error.value = e.message
  }
}
onMounted(load)
</script>
