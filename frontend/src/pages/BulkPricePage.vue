<template>
  <PageHeader :title="__('Bulk price update')" />
  <div class="min-w-0 flex-1 overflow-auto px-4 py-3" data-testid="bulk-price">
    <div class="mb-3 flex flex-wrap items-end gap-2">
      <FormControl v-model="percent" type="number" :label="__('Change by %')" class="w-32" data-testid="bp-percent" />
      <FormControl v-model="from" type="date" :label="__('Effective from (optional)')" class="w-44" data-testid="bp-from" />
      <Button :label="__('Preview')" :loading="busy === 'preview'" data-testid="bp-preview" @click="preview" />
      <Button variant="solid" :label="__('Apply')" :disabled="!rows.length" :loading="busy === 'apply'" data-testid="bp-apply" @click="apply" />
    </div>
    <p class="mb-3 text-sm text-ink-gray-5">{{ __('Without a date the rates change in place. With a date the old rates end the day before and new rows start on that date, so earlier bookings keep their price.') }}</p>
    <div v-if="error" class="mb-3 rounded bg-red-50 p-2.5 text-red-700" data-testid="bp-error">{{ error }}</div>
    <div v-if="done" class="mb-3 rounded bg-green-50 p-2.5 text-green-700" data-testid="bp-done">{{ __('{0} rates changed on {1} rate cards.', [done.changed, done.rate_cards.length]) }}</div>
    <p v-if="previewed && !rows.length" class="text-ink-gray-5" data-testid="bp-empty">{{ __('No rates would change.') }}</p>
    <table v-if="rows.length" class="w-full max-w-3xl border-collapse">
      <thead>
        <tr>
          <th v-for="h in ['Rate card', 'Time unit', 'Now', 'After']" :key="h" :class="[th, h === 'Now' || h === 'After' ? 'text-end' : '']">{{ __(h) }}</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="r in rows" :key="r.row" data-testid="bp-row">
          <td :class="td">{{ r.rate_card }}</td>
          <td :class="td">{{ r.time_unit }}</td>
          <td :class="[td, 'text-end tabular-nums']">{{ fmtMoney(r.old) }}</td>
          <td :class="[td, 'text-end tabular-nums font-medium']">{{ fmtMoney(r.new) }}</td>
        </tr>
      </tbody>
    </table>
  </div>
</template>

<script setup>
import { Button, FormControl } from 'frappe-ui'
import { ref } from 'vue'
import PageHeader from '../components/PageHeader.vue'
import { api } from '../lib/api'
import { fmtMoney } from '../lib/format'
import { __ } from '../lib/translate'

const th = 'bg-surface-gray-1 px-2.5 py-1.5 text-start text-sm font-medium text-ink-gray-5'
const td = 'border-b px-2.5 py-2 text-ink-gray-7'
const percent = ref(5)
const from = ref('')
const rows = ref([])
const previewed = ref(false)
const done = ref(null)
const error = ref('')
const busy = ref('')

const args = () => ({ percent: Number(percent.value), effective_from: from.value || undefined })

async function run(key, method, then) {
  busy.value = key
  error.value = ''
  try {
    then(await api(method, args()))
  } catch (e) {
    error.value = e.messages?.[0] || e.message
  } finally {
    busy.value = ''
  }
}

const preview = () =>
  run('preview', 'bulk_price.preview', (r) => {
    rows.value = r
    previewed.value = true
    done.value = null
  })
// Apply once per confirmation: a second run would raise the new rates again, so the preview is cleared.
const apply = () =>
  run('apply', 'bulk_price.apply_change', (r) => {
    done.value = r
    rows.value = []
    previewed.value = false
  })
</script>
