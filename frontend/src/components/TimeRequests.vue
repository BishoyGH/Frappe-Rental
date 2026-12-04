<template>
  <div data-testid="time-requests">
    <div v-if="error" class="mb-2 rounded bg-red-50 p-2.5 text-red-700" data-testid="tr-error">{{ error }}</div>
    <div v-for="r in rows" :key="r.name" class="mb-1 flex justify-between border-b py-1" data-testid="tr-row">
      <span>
        {{ __(r.kind) }} · {{ fmtDate(r.requested_time, true) }}
        <span v-if="r.status === 'Approved' && r.fee > 0" class="text-sm text-ink-gray-5">· {{ __('Fee') }} {{ fmtMoney(r.fee) }}</span>
        <span v-if="r.decision_note" class="text-sm text-ink-gray-5">· {{ r.decision_note }}</span>
      </span>
      <Badge :label="__(r.status)" :theme="{ Approved: 'green', Declined: 'red' }[r.status] || 'orange'" />
    </div>
    <form class="mt-2 grid max-w-xl grid-cols-2 gap-3" @submit.prevent="send">
      <FormControl v-model="kind" type="select" :label="__('Request')" :options="kinds" data-testid="tr-kind" />
      <FormControl v-model="when" type="datetime-local" :label="__('Time')" data-testid="tr-time" />
      <FormControl v-model="note" class="col-span-2" type="text" :label="__('Note (optional)')" data-testid="tr-note" />
      <div class="col-span-2"><Button type="submit" variant="solid" :label="__('Send request')" :loading="busy" :disabled="!when" data-testid="tr-send" /></div>
    </form>
  </div>
</template>

<script setup>
import { Badge, Button, FormControl } from 'frappe-ui'
import { onMounted, ref } from 'vue'
import { api } from '../lib/api'
import { fmtDate, fmtMoney, fromInput } from '../lib/format'
import { __ } from '../lib/translate'

const props = defineProps({ name: { type: String, required: true } })
const rows = ref([])
const kind = ref('Early check-in')
const when = ref('')
const note = ref('')
const busy = ref(false)
const error = ref('')
const kinds = ['Early check-in', 'Late check-out'].map((v) => ({ label: __(v), value: v }))
const errText = (e) => e.messages?.[0] || e.message || __('Something went wrong')

const load = async () => (rows.value = await api('time_requests.my_time_requests', { name: props.name }))
async function send() {
  busy.value = true
  error.value = ''
  try {
    await api('time_requests.request_time', { name: props.name, kind: kind.value, requested_time: fromInput(when.value), note: note.value || undefined })
    when.value = ''
    note.value = ''
    await load()
  } catch (e) {
    error.value = errText(e)
  } finally {
    busy.value = false
  }
}
onMounted(() => load().catch((e) => (error.value = errText(e))))
</script>
