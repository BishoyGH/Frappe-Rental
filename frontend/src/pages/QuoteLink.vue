<template>
  <div class="mx-auto max-w-xl px-4 py-8" data-testid="ql">
    <h1 class="mb-3 text-xl font-semibold">{{ __('Your quote') }}</h1>
    <div v-if="error" class="mb-3 rounded bg-red-50 p-2.5 text-red-700" data-testid="ql-error">{{ error }}</div>
    <div v-if="q" class="rounded border p-4">
      <div class="mb-1 flex items-center justify-between">
        <span class="font-medium">{{ q.item }} × {{ q.qty }}</span>
        <span data-testid="ql-status"><Badge :label="__(q.status)" :theme="theme" /></span>
      </div>
      <p class="text-ink-gray-6">{{ fmtDate(q.from_datetime, true) }} → {{ fmtDate(q.to_datetime, true) }}</p>
      <p class="my-3 text-2xl font-semibold" data-testid="ql-total">{{ Number(q.total).toFixed(2) }} {{ q.currency }}</p>
      <p v-if="q.can_respond" class="text-sm text-ink-gray-5">{{ __('We hold these dates for you until {0}.', [fmtDate(q.valid_until)]) }}</p>
      <div v-if="q.can_respond" class="mt-4 flex gap-2">
        <Button variant="solid" :label="__('Accept quote')" :loading="busy" data-testid="ql-accept" @click="respond(1)" />
        <Button :label="__('Decline')" :loading="busy" data-testid="ql-decline" @click="respond(0)" />
      </div>
      <p v-else-if="q.status === 'Converted'" class="mt-3 text-green-800" data-testid="ql-done">{{ __('Thank you. Your booking is confirmed.') }}</p>
      <p v-else-if="q.status === 'Declined'" class="mt-3 text-ink-gray-6">{{ __('You declined this quote.') }}</p>
      <p v-else class="mt-3 text-ink-gray-6">{{ __('This quote is no longer open. Ask us for a new one.') }}</p>
    </div>
  </div>
</template>

<script setup>
import { Badge, Button } from 'frappe-ui'
import { computed, onMounted, ref } from 'vue'
import { api } from '../lib/api'
import { fmtDate } from '../lib/format'
import { __ } from '../lib/translate'

const props = defineProps({ token: { type: String, required: true } })
const q = ref(null)
const busy = ref(false)
const error = ref('')
const theme = computed(() => ({ Sent: 'blue', Converted: 'green', Declined: 'red', Expired: 'orange' })[q.value?.status] || 'gray')
const errText = (e) => e.messages?.[0] || e.message || __('Something went wrong')

async function load() {
  try {
    q.value = await api('quote.view_by_token', { token: props.token })
  } catch (e) {
    error.value = __('This quote link is not valid')
  }
}
async function respond(accept) {
  busy.value = true
  error.value = ''
  try {
    q.value = await api('quote.respond_by_token', { token: props.token, accept })
  } catch (e) {
    error.value = errText(e)
  } finally {
    busy.value = false
  }
}
onMounted(load)
</script>
