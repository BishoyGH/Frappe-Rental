<template>
  <div data-testid="messages">
    <div v-if="error" class="mb-2 rounded bg-red-50 p-2.5 text-red-700" data-testid="msg-error">{{ error }}</div>
    <p v-if="loaded && !rows.length" class="mb-2 text-ink-gray-5" data-testid="msg-empty">{{ __('No messages yet.') }}</p>
    <ul class="mb-3 flex max-w-2xl flex-col gap-2">
      <li
        v-for="m in rows"
        :key="m.name"
        class="max-w-[85%] rounded-lg px-3 py-2"
        :class="m.sender_type === mine ? 'self-end bg-surface-gray-3' : 'self-start border'"
        data-testid="msg-row"
      >
        <div class="whitespace-pre-wrap">{{ m.body }}</div>
        <div class="mt-0.5 text-xs text-ink-gray-5">{{ __(m.sender_type) }} · {{ fmtDate(m.creation, true) }}</div>
      </li>
    </ul>
    <form class="flex max-w-2xl items-end gap-2" @submit.prevent="send">
      <FormControl v-model="body" class="flex-1" type="textarea" :rows="2" :label="__('Message')" :maxlength="1000" data-testid="msg-body" />
      <Button type="submit" variant="solid" :label="__('Send')" :loading="busy" :disabled="!body.trim()" data-testid="msg-send" />
    </form>
  </div>
</template>

<script setup>
import { Button, FormControl } from 'frappe-ui'
import { computed, onMounted, ref } from 'vue'
import { api } from '../lib/api'
import { fmtDate } from '../lib/format'
import { __ } from '../lib/translate'

// One thread per booking. `staff` picks the staff endpoints; otherwise the signed-in customer's own.
const props = defineProps({ name: { type: String, required: true }, staff: { type: Boolean, default: false } })
const rows = ref([])
const body = ref('')
const busy = ref(false)
const error = ref('')
const loaded = ref(false)
const mine = computed(() => (props.staff ? 'Staff' : 'Customer'))
const errText = (e) => e.messages?.[0] || e.message || __('Something went wrong')

async function load() {
  try {
    rows.value = await api(props.staff ? 'booking_messages.staff_messages' : 'booking_messages.my_messages', { name: props.name })
    loaded.value = true
  } catch (e) {
    error.value = errText(e)
  }
}
async function send() {
  busy.value = true
  error.value = ''
  try {
    await api(props.staff ? 'booking_messages.send_staff_message' : 'booking_messages.send_my_message', { name: props.name, body: body.value })
    body.value = ''
    await load()
  } catch (e) {
    error.value = errText(e)
  } finally {
    busy.value = false
  }
}
onMounted(load)
</script>
