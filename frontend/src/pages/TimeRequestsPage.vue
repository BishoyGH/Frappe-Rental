<template>
  <PageHeader :title="__('Time requests')" />
  <div class="min-w-0 flex-1 overflow-auto px-4 py-3" data-testid="time-requests-page">
    <div class="mb-3">
      <FormControl v-model="status" type="select" :label="__('Status')" :options="statuses" data-testid="tq-status" @update:model-value="load" />
    </div>
    <div v-if="error" class="mb-3 rounded bg-red-50 p-2.5 text-red-700" data-testid="tq-error">{{ error }}</div>
    <p v-if="loaded && !rows.length" class="text-ink-gray-5" data-testid="tq-empty">{{ __('No requests.') }}</p>
    <table v-if="rows.length" class="w-full max-w-5xl border-collapse">
      <thead><tr><th v-for="h in ['Booking', 'Request', 'Time', 'Note', '']" :key="h" :class="th">{{ __(h) }}</th></tr></thead>
      <tbody>
        <tr v-for="r in rows" :key="r.name" data-testid="tq-row">
          <td :class="td"><router-link :to="{ name: 'BookingDetail', params: { name: r.rental_booking } }" class="text-ink-blue-3 hover:underline">{{ r.rental_booking }}</router-link></td>
          <td :class="td">{{ __(r.kind) }}</td>
          <td :class="td">{{ fmtDate(r.requested_time, true) }}</td>
          <td :class="td">{{ r.note || '-' }}</td>
          <td :class="td">
            <div v-if="r.status === 'Pending'" class="flex items-center gap-2">
              <FormControl v-model="fees[r.name]" type="number" :placeholder="__('Fee')" class="w-24" data-testid="tq-fee" />
              <FormControl v-model="notes[r.name]" type="text" :placeholder="__('Note')" data-testid="tq-note" />
              <Button size="sm" variant="solid" :label="__('Approve')" data-testid="tq-approve" @click="decide(r, 1)" />
              <Button size="sm" :label="__('Decline')" data-testid="tq-decline" @click="decide(r, 0)" />
            </div>
            <Badge v-else :label="__(r.status)" :theme="r.status === 'Approved' ? 'green' : 'red'" />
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
const status = ref('Pending')
const statuses = ['Pending', 'Approved', 'Declined'].map((v) => ({ label: __(v), value: v }))
const rows = ref([])
const fees = reactive({})
const notes = reactive({})
const loaded = ref(false)
const error = ref('')
const errText = (e) => e.messages?.[0] || e.message || __('Something went wrong')

async function load() {
  error.value = ''
  try {
    rows.value = await api('time_requests.time_request_list', { status: status.value })
    loaded.value = true
  } catch (e) {
    error.value = errText(e)
  }
}
async function decide(r, approve) {
  error.value = ''
  try {
    await api('time_requests.decide_time_request', { name: r.name, approve, fee: Number(fees[r.name] || 0), note: notes[r.name] || undefined })
    await load()
  } catch (e) {
    error.value = errText(e)
  }
}
onMounted(load)
</script>
