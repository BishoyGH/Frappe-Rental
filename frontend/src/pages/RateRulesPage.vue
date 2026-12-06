<template>
  <PageHeader :title="__('Rate rules')" icon="⏱️" :hint="__('What an hour of work costs. The most specific rule wins: a rule for one contract beats one for a provider, which beats one for a rental type, which beats a rule with none of them.')" />
  <div class="min-w-0 flex-1 overflow-auto px-4 py-3" data-testid="rate-rules">
    <div v-if="error" class="mb-3 rounded bg-red-50 p-2.5 text-red-700" data-testid="rr-error">{{ error }}</div>
    <div v-if="saved" class="mb-3 rounded bg-surface-green-2 p-2.5 text-ink-green-3" data-testid="rr-saved">{{ __('Saved') }}</div>
    <p v-if="loaded && !rows.length" class="mb-3 text-ink-gray-5" data-testid="rr-empty">{{ __('No rules yet. Hours are billed at the rate on the timesheet.') }}</p>
    <div class="overflow-x-auto">
      <table v-if="rows.length" class="mb-3 border-collapse text-sm" data-testid="rr-table">
        <thead><tr><th v-for="c in cols" :key="c.key" :class="th">{{ __(c.label) }}</th><th :class="th"></th></tr></thead>
        <tbody>
          <tr v-for="(r, i) in rows" :key="i" data-testid="rr-row">
            <td v-for="c in cols" :key="c.key" class="border-b px-1.5 py-1.5"><FormControl :aria-label="__(c.label)" v-model="r[c.key]" :type="c.type" :data-testid="`rr-${c.key}`" class="min-w-24" /></td>
            <td class="border-b px-1.5"><Button size="sm" :label="__('Remove')" @click="rows.splice(i, 1)" /></td>
          </tr>
        </tbody>
      </table>
    </div>
    <div class="flex gap-2">
      <Button :label="__('Add rule')" data-testid="rr-add" @click="rows.push({ overtime_multiplier: 1.5 })" />
      <Button variant="solid" :label="__('Save rules')" :loading="busy" data-testid="rr-save" @click="save" />
    </div>
  </div>
</template>

<script setup>
import { Button, FormControl } from 'frappe-ui'
import { onMounted, ref } from 'vue'
import PageHeader from '../components/PageHeader.vue'
import { api } from '../lib/api'
import { __ } from '../lib/translate'

const th = 'bg-surface-gray-1 px-2.5 py-1.5 text-start text-sm font-medium text-ink-gray-5'
const cols = [
  { key: 'rental_contract', label: 'Contract', type: 'text' },
  { key: 'provider', label: 'Provider', type: 'text' },
  { key: 'rental_type', label: 'Rental type', type: 'text' },
  { key: 'hourly_rate', label: 'Hourly rate', type: 'number' },
  { key: 'overtime_after_hours', label: 'Overtime after (h)', type: 'number' },
  { key: 'overtime_multiplier', label: 'Overtime multiplier', type: 'number' },
  { key: 'minimum_hours', label: 'Minimum hours', type: 'number' },
  { key: 'visit_fee', label: 'Per-visit fee', type: 'number' },
  { key: 'visit_included_hours', label: 'Included hours', type: 'number' },
]
const rows = ref([])
const loaded = ref(false)
const busy = ref(false)
const error = ref('')
const saved = ref(false)
const errText = (e) => e.messages?.[0] || e.message || __('Something went wrong')

async function load() {
  try {
    rows.value = await api('timesheets.rate_rules')
  } catch (e) {
    error.value = errText(e)
  }
  loaded.value = true
}
async function save() {
  busy.value = true
  error.value = ''
  saved.value = false
  try {
    rows.value = await api('timesheets.save_rate_rules', { rules: JSON.stringify(rows.value) })
    saved.value = true
  } catch (e) {
    error.value = errText(e)
  } finally {
    busy.value = false
  }
}
onMounted(load)
</script>
