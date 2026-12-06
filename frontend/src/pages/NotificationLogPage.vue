<template>
  <PageHeader :title="__('Notification log')" />
  <div class="min-w-0 flex-1 overflow-auto px-4 py-3" data-testid="notification-log">
    <div class="mb-3 flex flex-wrap items-end gap-2">
      <FormControl :aria-label="__('Status')" v-model="status" type="select" :options="statusOptions" data-testid="notif-status" @update:model-value="load" />
      <Button :label="__('Refresh')" data-testid="notif-refresh" @click="load" />
    </div>
    <div v-if="error" class="mb-3 rounded bg-red-50 p-2.5 text-red-700" data-testid="notif-error">{{ error }}</div>
    <p v-if="loaded && !rows.length" class="text-ink-gray-5" data-testid="notif-empty">{{ __('No messages found') }}</p>
    <table v-if="rows.length" class="w-full text-left text-sm">
      <thead>
        <tr class="border-b text-ink-gray-5">
          <th class="py-1.5 pr-3">{{ __('When') }}</th>
          <th class="pr-3">{{ __('Event') }}</th>
          <th class="pr-3">{{ __('Recipients') }}</th>
          <th class="pr-3">{{ __('Status') }}</th>
          <th class="pr-3">{{ __('Error') }}</th>
          <th></th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="r in rows" :key="r.name" class="border-b" data-testid="notif-row">
          <td class="py-1.5 pr-3">{{ r.creation }}</td>
          <td class="pr-3">{{ r.event || r.reference_name }}</td>
          <td class="pr-3">{{ r.recipients.join(', ') }}</td>
          <td class="pr-3">
            <span class="rounded px-1.5 py-0.5 text-xs" :class="badge(r.status)">{{ r.status }}</span>
          </td>
          <td class="max-w-xs truncate pr-3 text-ink-gray-5" :title="r.error">{{ r.error }}</td>
          <td>
            <Button v-if="r.can_resend" :label="__('Resend')" size="sm" data-testid="notif-resend" @click="resend(r)" />
          </td>
        </tr>
      </tbody>
    </table>
  </div>
</template>

<script setup>
import { Button, FormControl } from 'frappe-ui'
import { computed, onMounted, ref } from 'vue'
import PageHeader from '../components/PageHeader.vue'
import { api } from '../lib/api'
import { __ } from '../lib/translate'

const status = ref('')
const rows = ref([])
const loaded = ref(false)
const error = ref('')
const statusOptions = computed(() => [
  { label: __('All statuses'), value: '' },
  ...['Not Sent', 'Sending', 'Sent', 'Error', 'Expired'].map((s) => ({ label: s, value: s })),
])
const badge = (s) =>
  s === 'Sent' ? 'bg-green-50 text-green-700' : s === 'Error' || s === 'Expired' ? 'bg-red-50 text-red-700' : 'bg-gray-100 text-ink-gray-6'

async function load() {
  error.value = ''
  try {
    rows.value = await api('notification_log.list_messages', status.value ? { status: status.value } : {})
    loaded.value = true
  } catch (e) {
    error.value = e.message
  }
}
async function resend(r) {
  try {
    await api('notification_log.resend', { name: r.name })
    await load()
  } catch (e) {
    error.value = e.message
  }
}
onMounted(load)
</script>
