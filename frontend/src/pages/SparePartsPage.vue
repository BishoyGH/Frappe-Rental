<template>
  <PageHeader :title="__('Spare parts')" icon="🔧" :hint="__('Parts and consumables in stock. Mark an Item as a rental spare part in ERPNext to list it here. Low items are at or under their reorder level.')" />
  <div class="min-w-0 flex-1 overflow-auto px-4 py-3" data-testid="spare-parts">
    <div class="mb-3 flex items-end gap-3">
      <FormControl v-model="onlyLow" type="checkbox" :label="__('Only low stock')" data-testid="sp-low" @update:model-value="load" />
      <Button :label="__('Refresh')" @click="load" />
    </div>
    <div v-if="error" class="mb-3 rounded bg-red-50 p-2.5 text-red-700" data-testid="sp-error">{{ error }}</div>
    <p v-if="loaded && !rows.length" class="text-ink-gray-5" data-testid="sp-empty">{{ __('No spare parts to show.') }}</p>
    <table v-if="rows.length" class="w-full max-w-4xl border-collapse">
      <thead><tr><th v-for="h in ['Part', 'Warehouse', 'On hand', 'Reorder at', 'Status']" :key="h" :class="th">{{ __(h) }}</th></tr></thead>
      <tbody>
        <tr v-for="r in rows" :key="r.item_code + r.warehouse" :class="r.low ? 'bg-red-50' : ''" data-testid="sp-row">
          <td :class="td">{{ r.item_name || r.item_code }}<span class="ms-1 text-ink-gray-5">{{ r.item_code }}</span></td>
          <td :class="td">{{ r.warehouse || '-' }}</td>
          <td :class="td">{{ r.qty }}</td>
          <td :class="td">{{ r.reorder_level || '-' }}</td>
          <td :class="td"><Badge :label="r.low ? __('Low') : __('OK')" :theme="r.low ? 'red' : 'green'" /></td>
        </tr>
      </tbody>
    </table>
  </div>
</template>

<script setup>
import { Badge, Button, FormControl } from 'frappe-ui'
import { onMounted, ref } from 'vue'
import PageHeader from '../components/PageHeader.vue'
import { api } from '../lib/api'
import { __ } from '../lib/translate'

const th = 'bg-surface-gray-1 px-2.5 py-1.5 text-start text-sm font-medium text-ink-gray-5'
const td = 'border-b px-2.5 py-2 text-ink-gray-7'
const rows = ref([])
const onlyLow = ref(false)
const loaded = ref(false)
const error = ref('')
async function load() {
  error.value = ''
  try {
    rows.value = await api('spare_parts.levels', { only_low: onlyLow.value ? 1 : 0 })
  } catch (e) {
    error.value = e.messages?.[0] || e.message
  }
  loaded.value = true
}
onMounted(load)
</script>
