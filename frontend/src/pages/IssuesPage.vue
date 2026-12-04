<template>
  <PageHeader :title="__('Customer issues')" />
  <div class="min-w-0 flex-1 overflow-auto px-4 py-3" data-testid="issues">
    <div class="mb-3">
      <FormControl v-model="status" type="select" :label="__('Status')" :options="statuses" data-testid="is-status" @update:model-value="load" />
    </div>
    <div v-if="error" class="mb-3 rounded bg-red-50 p-2.5 text-red-700" data-testid="is-error">{{ error }}</div>
    <p v-if="loaded && !rows.length" class="text-ink-gray-5" data-testid="is-empty">{{ __('No issues.') }}</p>
    <table v-if="rows.length" class="w-full max-w-5xl border-collapse">
      <thead><tr><th v-for="h in ['Booking', 'Unit', 'Problem', 'Reported', '']" :key="h" :class="th">{{ __(h) }}</th></tr></thead>
      <tbody>
        <tr v-for="r in rows" :key="r.name" data-testid="is-row">
          <td :class="td"><router-link :to="{ name: 'BookingDetail', params: { name: r.rental_booking } }" class="text-ink-blue-3 hover:underline">{{ r.rental_booking }}</router-link></td>
          <td :class="td">{{ r.rental_unit || '-' }}</td>
          <td :class="td">{{ r.description }} <a v-if="r.photo" :href="r.photo" target="_blank" class="text-ink-blue-3 hover:underline">{{ __('Photo') }}</a></td>
          <td :class="td">{{ fmtDate(r.creation, true) }}</td>
          <td :class="td">
            <div v-if="r.status === 'Open'" class="flex items-center gap-2">
              <FormControl v-model="notes[r.name]" type="text" :placeholder="__('What was done')" data-testid="is-note" />
              <Button size="sm" variant="solid" :label="__('Resolve')" data-testid="is-resolve" @click="resolve(r)" />
            </div>
            <Badge v-else :label="__('Resolved')" theme="green" />
          </td>
        </tr>
      </tbody>
    </table>
  </div>
</template>

<script setup>
import { Badge, Button, FormControl } from 'frappe-ui'
import { onMounted, reactive, ref } from 'vue'
import PageHeader from '../components/PageHeader.vue'
import { api } from '../lib/api'
import { fmtDate } from '../lib/format'
import { __ } from '../lib/translate'

const th = 'bg-surface-gray-1 px-2.5 py-1.5 text-start text-sm font-medium text-ink-gray-5'
const td = 'border-b px-2.5 py-2 text-ink-gray-7'
const status = ref('Open')
const statuses = ['Open', 'Resolved'].map((v) => ({ label: __(v), value: v }))
const rows = ref([])
const notes = reactive({})
const loaded = ref(false)
const error = ref('')
const errText = (e) => e.messages?.[0] || e.message || __('Something went wrong')

async function load() {
  error.value = ''
  try {
    rows.value = await api('issues.issue_list', { status: status.value })
    loaded.value = true
  } catch (e) {
    error.value = errText(e)
  }
}
async function resolve(r) {
  error.value = ''
  try {
    await api('issues.resolve_issue', { name: r.name, resolution: notes[r.name] || undefined })
    await load()
  } catch (e) {
    error.value = errText(e)
  }
}
onMounted(load)
</script>
