<template>
  <PageHeader :title="__('Webhooks')" />
  <div class="min-w-0 flex-1 overflow-auto px-4 py-3" data-testid="webhooks">
    <p class="mb-3 max-w-3xl text-ink-gray-6">
      {{ __('Send rental events to Zapier, n8n or your own system. Each delivery is signed: check the X-Frappe-Webhook-Signature header (base64 HMAC-SHA256 of the body) with your secret.') }}
    </p>
    <div v-if="error" class="mb-3 rounded bg-red-50 p-2.5 text-red-700" data-testid="wh-error">{{ error }}</div>
    <div v-if="message" class="mb-3 rounded bg-green-50 p-2.5 text-green-800" data-testid="wh-message">{{ message }}</div>

    <h2 class="mb-2 text-base font-semibold">{{ __('Endpoints') }}</h2>
    <p v-if="loaded && !endpoints.length" class="mb-2 text-ink-gray-5" data-testid="wh-empty">{{ __('No endpoints yet.') }}</p>
    <table v-if="endpoints.length" class="mb-3 w-full max-w-5xl border-collapse">
      <thead><tr><th v-for="h in ['URL', 'Events', 'Last delivery', '']" :key="h" :class="th">{{ __(h) }}</th></tr></thead>
      <tbody>
        <tr v-for="e in endpoints" :key="e.name" data-testid="wh-row">
          <td :class="td" class="break-all">{{ e.url }}</td>
          <td :class="td">{{ e.events || __('All events') }}</td>
          <td :class="td">{{ e.last_status || '-' }}</td>
          <td :class="td">
            <div class="flex gap-2">
              <Button size="sm" :label="e.enabled ? __('Turn off') : __('Turn on')" data-testid="wh-toggle" @click="toggle(e)" />
            </div>
          </td>
        </tr>
      </tbody>
    </table>
    <form class="mb-6 grid max-w-3xl grid-cols-2 gap-3" data-testid="wh-form" @submit.prevent="add">
      <FormControl v-model="form.url" type="text" :label="__('URL (https)')" data-testid="wh-url" />
      <FormControl v-model="form.events" type="text" :label="__('Events (comma separated, empty = all)')" data-testid="wh-events" />
      <FormControl v-model="form.secret" type="password" :label="__('Secret')" data-testid="wh-secret" />
      <div class="col-span-2"><Button type="submit" variant="solid" :label="__('Add endpoint')" :disabled="!form.url" data-testid="wh-add" /></div>
    </form>

    <details class="mb-6 max-w-3xl" data-testid="wh-catalogue">
      <summary class="cursor-pointer font-semibold">{{ __('Events you can listen to') }} ({{ catalogue.length }})</summary>
      <p class="my-2 text-sm text-ink-gray-5">{{ __('Every body is {"id", "event", "created", "data"}. The data keys depend on the event.') }}</p>
      <ul class="columns-2 text-sm text-ink-gray-7">
        <li v-for="c in catalogue" :key="c.event">{{ c.event }}</li>
      </ul>
    </details>

    <h2 class="mb-2 text-base font-semibold">{{ __('Delivery log') }}</h2>
    <div class="mb-3"><FormControl v-model="status" type="select" :label="__('Status')" :options="statuses" data-testid="wh-status" @update:model-value="loadDeliveries" /></div>
    <p v-if="loaded && !deliveries.length" class="text-ink-gray-5" data-testid="wh-no-deliveries">{{ __('No deliveries.') }}</p>
    <table v-if="deliveries.length" class="w-full max-w-5xl border-collapse">
      <thead><tr><th v-for="h in ['Event', 'Status', 'Answer', 'When']" :key="h" :class="th">{{ __(h) }}</th></tr></thead>
      <tbody>
        <tr v-for="d in deliveries" :key="d.name" data-testid="wh-delivery">
          <td :class="td">{{ d.event }}</td>
          <td :class="td"><Badge :label="__(d.status)" :theme="{ Delivered: 'green', Failed: 'red' }[d.status] || 'orange'" /></td>
          <td :class="td">{{ d.error || '-' }}</td>
          <td :class="td">{{ fmtDate(d.creation, true) }}</td>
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
const endpoints = ref([])
const catalogue = ref([])
const deliveries = ref([])
const status = ref('')
const statuses = [{ label: __('All'), value: '' }, ...['Delivered', 'Failed'].map((v) => ({ label: __(v), value: v }))]
const form = reactive({ url: '', events: '', secret: '' })
const loaded = ref(false)
const error = ref('')
const message = ref('')
const errText = (e) => e.messages?.[0] || e.message || __('Something went wrong')

async function loadDeliveries() {
  deliveries.value = await api('webhooks.delivery_list', { status: status.value || undefined })
}
async function load() {
  const out = await api('webhooks.webhook_list')
  endpoints.value = out.endpoints
  catalogue.value = out.catalogue
  await loadDeliveries()
  loaded.value = true
}
async function run(fn, done) {
  error.value = message.value = ''
  try {
    await fn()
    await load()
    if (done) message.value = done
  } catch (e) {
    error.value = errText(e)
  }
}
const add = () =>
  run(async () => {
    await api('webhooks.save_webhook', { url: form.url, events: form.events || undefined, secret: form.secret || undefined })
    form.url = form.events = form.secret = ''
  }, __('Endpoint added'))
const toggle = (e) => run(() => api('webhooks.set_webhook_enabled', { name: e.name, enabled: e.enabled ? 0 : 1 }))
onMounted, reactive, ref } from 'vue'
import PageHeader from '../components/PageHeader.vue'
import { api } from '../lib/api'
import { fmtDate } from '../lib/format'
import { __ } from '../lib/translate'

const th = 'bg-surface-gray-1 px-2.5 py-1.5 text-start text-sm font-medium text-ink-gray-5'
const td = 'border-b px-2.5 py-2 text-ink-gray-7'
const endpoints = ref([])
const catalogue = ref([])
const deliveries = ref([])
const status = ref('')
const statuses = [{ label: __('All'), value: '' }, ...['Delivered', 'Failed'].map((v) => ({ label: __(v), value: v }))]
const form = reactive({ url: '', events: '', secret: '' })
const loaded = ref(false)
const error = ref('')
const message = ref('')
const errText = (e) => e.messages?.[0] || e.message || __('Something went wrong')

async function loadDeliveries() {
  deliveries.value = await api('webhooks.delivery_list', { status: status.value || undefined })
}
async function load() {
  const out = await api('webhooks.webhook_list')
  endpoints.value = out.endpoints
  catalogue.value = out.catalogue
  await loadDeliveries()
  loaded.value = true
}
async function run(fn, done) {
  error.value = message.value = ''
  try {
    await fn()
    await load()
    if (done) message.value = done
  } catch (e) {
    error.value = errText(e)
  }
}
const add = () =>
  run(async () => {
    await api('webhooks.save_webhook', { url: form.url, events: form.events || undefined, secret: form.secret || undefined })
    form.url = form.events = form.secret = ''
  }, __('Endpoint added'))
const toggle = (e) => run(() => api('webhooks.set_webhook_enabled', { name: e.name, enabled: e.enabled ? 0 : 1 }))
const ping = (e) =>
  run(async () => {
    const out = await api('webhooks.ping_webhook', { name: e.name })
    message.value = out.status === 'Delivered' ? __('Test delivered') : __('Test failed. See the delivery log.')
  })
const retry = (d) => run(() => api('webhooks.retry_delivery', { name: d.name }))
onMounted(() => load().catch((e) => (error.value = errText(e))))
</script>
