<template>
  <PageHeader :title="__('Scheduled reports')" />
  <div class="min-w-0 flex-1 overflow-auto px-4 py-3" data-testid="sched-page">
    <p class="mb-2 text-sm text-ink-gray-5">{{ __('Email a report as CSV or PDF every day, week or month. A report runs with the rights of the person who created it.') }}</p>
    <div v-if="error" class="mb-3 rounded bg-red-50 p-2.5 text-red-700" data-testid="sched-error">{{ error }}</div>
    <div v-if="note" class="mb-3 rounded bg-green-50 p-2.5 text-green-700" data-testid="sched-note">{{ note }}</div>
    <p v-if="loaded && !rows.length" class="mb-2 text-ink-gray-5" data-testid="sched-empty">{{ __('No scheduled reports yet.') }}</p>
    <table v-if="rows.length" class="mb-4 w-full max-w-5xl border-collapse">
      <thead><tr><th v-for="h in ['Title', 'Frequency', 'Format', 'Recipients', 'Last sent', '']" :key="h" :class="th">{{ __(h) }}</th></tr></thead>
      <tbody>
        <tr v-for="r in rows" :key="r.name" data-testid="sched-row">
          <td :class="td">{{ r.title }}<span v-if="!r.enabled" class="ms-1 text-ink-gray-4">({{ __('off') }})</span><div v-if="r.last_error" class="text-xs text-red-700">{{ r.last_error }}</div></td>
          <td :class="td">{{ __(r.frequency) }}</td>
          <td :class="td">{{ r.report_format }}</td>
          <td :class="td">{{ r.recipients }}</td>
          <td :class="td">{{ r.last_sent_on || '-' }}</td>
          <td :class="td">
            <template v-if="canEdit">
              <Button size="sm" :label="__('Send now')" data-testid="sched-send" @click="send(r)" />
              <Button size="sm" class="ms-1" :label="r.enabled ? __('Turn off') : __('Turn on')" @click="toggle(r)" />
              <Button size="sm" class="ms-1" :label="__('Delete')" @click="remove(r)" />
            </template>
          </td>
        </tr>
      </tbody>
    </table>
    <form v-if="canEdit" class="grid max-w-3xl grid-cols-2 gap-3" data-testid="sched-form" @submit.prevent="add">
      <FormControl v-model="f.title" type="text" :label="__('Title')" data-testid="sched-title" />
      <FormControl v-model="f.recipients" type="text" :label="__('Recipients (separate with commas)')" data-testid="sched-recipients" />
      <FormControl v-model="f.frequency" type="select" :label="__('Frequency')" :options="freqs" data-testid="sched-frequency" />
      <FormControl v-model="f.report_format" type="select" :label="__('Format')" :options="['CSV', 'PDF']" data-testid="sched-format" />
      <FormControl v-model="f.definition" type="textarea" :rows="4" class="col-span-2" :label="__('Report definition (JSON from the report builder)')" data-testid="sched-definition" />
      <div class="col-span-2"><Button type="submit" variant="solid" :label="__('Add schedule')" data-testid="sched-add" /></div>
    </form>
  </div>
</template>

<script setup>
import { Button, FormControl } from 'frappe-ui'
import { onMounted, reactive, ref } from 'vue'
import PageHeader from '../components/PageHeader.vue'
import { api } from '../lib/api'
import { __ } from '../lib/translate'

const th = 'bg-surface-gray-1 px-2.5 py-1.5 text-start text-sm font-medium text-ink-gray-5'
const td = 'border-b px-2.5 py-2 text-ink-gray-7 align-top'
const freqs = [
  { label: __('Daily'), value: 'Daily' },
  { label: __('Weekly'), value: 'Weekly' },
  { label: __('Monthly'), value: 'Monthly' },
]
const rows = ref([])
const canEdit = ref(false)
const loaded = ref(false)
const error = ref('')
const note = ref('')
const f = reactive({ title: '', recipients: '', frequency: 'Weekly', report_format: 'CSV', definition: '{"doctype": "Rental Booking", "columns": ["name", "customer", "status", "grand_total"]}' })
const errText = (e) => e.messages?.[0] || e.message || __('Something went wrong')

async function load() {
  try {
    const res = await api('scheduled_reports.list_schedules')
    rows.value = res.rows
    canEdit.value = res.can_edit
    loaded.value = true
  } catch (e) {
    error.value = errText(e)
  }
}
async function run(fn, message) {
  error.value = ''
  note.value = ''
  try {
    await fn()
    if (message) note.value = message
    await load()
  } catch (e) {
    error.value = errText(e)
  }
}
const add = () => run(() => api('scheduled_reports.save_schedule', { ...f }), __('Schedule added'))
const send = (r) => run(() => api('scheduled_reports.send_now', { name: r.name }), __('Report sent'))
const toggle = (r) => run(() => api('scheduled_reports.toggle_schedule', { name: r.name, enabled: r.enabled ? 0 : 1 }))
const remove = (r) => run(() => api('scheduled_reports.delete_schedule', { name: r.name }))
onMounted(load)
</script>
