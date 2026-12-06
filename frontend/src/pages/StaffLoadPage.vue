<template>
  <PageHeader :title="__('Staff load')" icon="👥" :hint="__('Handovers due each day against the staff on duty. A red day needs more people than are available.')" />
  <div class="min-w-0 flex-1 overflow-auto px-4 py-3" data-testid="staff-load">
    <div class="mb-3 flex items-end gap-2">
      <FormControl v-model="from" type="date" :label="__('From')" data-testid="sl-from" />
      <FormControl v-model="days" type="number" :label="__('Days')" class="w-24" data-testid="sl-days" />
      <Button :label="__('Refresh')" @click="load" />
    </div>
    <div v-if="error" class="mb-3 rounded bg-red-50 p-2.5 text-red-700" data-testid="sl-error">{{ error }}</div>
    <template v-if="data">
      <p class="mb-3 text-sm text-ink-gray-6" data-testid="sl-summary">
        {{ __('{0} staff linked to an Employee. One person handles about {1} handovers a day.', [data.staff_linked, data.per_staff]) }}
        <span v-if="!data.staff_linked" class="text-ink-red-3"> {{ __('Link users to Employees to see who is on duty.') }}</span>
      </p>
      <table class="w-full max-w-4xl border-collapse">
        <thead><tr><th v-for="h in ['Date', 'Check-outs', 'Returns', 'Staff on duty', 'Needed', 'Status']" :key="h" :class="th">{{ __(h) }}</th></tr></thead>
        <tbody>
          <tr v-for="d in data.days" :key="d.date" :class="d.overloaded ? 'bg-red-50' : ''" data-testid="sl-day">
            <td :class="td">{{ fmtDate(d.date) }}</td>
            <td :class="td">{{ d.checkouts }}</td>
            <td :class="td">{{ d.returns }}</td>
            <td :class="td" :title="d.on_duty.join(', ')">{{ d.staff }}</td>
            <td :class="td">{{ d.needed }}</td>
            <td :class="td"><Badge :label="d.overloaded ? __('{0} short', [d.short]) : d.handovers ? __('Covered') : __('Quiet')" :theme="d.overloaded ? 'red' : d.handovers ? 'green' : 'gray'" /></td>
          </tr>
        </tbody>
      </table>
    </template>
  </div>
</template>

<script setup>
import { Badge, Button, FormControl } from 'frappe-ui'
import { onMounted, ref } from 'vue'
import PageHeader from '../components/PageHeader.vue'
import { api } from '../lib/api'
import { fmtDate } from '../lib/format'
import { __ } from '../lib/translate'

const th = 'bg-surface-gray-1 px-2.5 py-1.5 text-start text-sm font-medium text-ink-gray-5'
const td = 'border-b px-2.5 py-2 text-ink-gray-7'
const from = ref('')
const days = ref(14)
const data = ref(null)
const error = ref('')
async function load() {
  error.value = ''
  try {
    data.value = await api('hr_load.staff_load', { from_date: from.value || undefined, days: Number(days.value) || 14 })
  } catch (e) {
    error.value = e.messages?.[0] || e.message
  }
}
onMounted(load)
</script>
