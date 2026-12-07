<template>
  <PageHeader
    :title="__('API access')"
    icon="🔑"
    :hint="__('Let another system check availability and create bookings. Each key has scopes (what it may do), a limit per minute, and a usage count. The secret is shown once: copy it before you leave this page.')"
  />
  <div class="min-w-0 flex-1 overflow-auto px-4 py-3" data-testid="api-access">
    <div v-if="error" class="mb-3 rounded bg-red-50 p-2.5 text-red-700" data-testid="api-error">{{ error }}</div>
    <div v-if="issued" class="mb-4 max-w-3xl rounded border border-amber-300 bg-amber-50 p-3" data-testid="api-token-box">
      <p class="mb-1 font-semibold">{{ __('Copy this key now. It will not be shown again.') }}</p>
      <code class="block break-all rounded bg-white p-2 text-sm" data-testid="api-token">{{ issued }}</code>
      <div class="mt-2 flex gap-2">
        <Button size="sm" :label="__('Copy')" data-testid="api-copy" @click="copy" />
        <Button size="sm" :label="__('I have saved it')" data-testid="api-saved" @click="issued = ''" />
      </div>
    </div>

    <h2 class="mb-2 text-base font-semibold">{{ __('Keys') }}</h2>
    <p v-if="loaded && !keys.length" class="mb-2 text-ink-gray-5" data-testid="api-empty">{{ __('No keys yet.') }}</p>
    <table v-if="keys.length" class="mb-3 w-full max-w-6xl border-collapse">
      <thead><tr><th v-for="h in ['Name', 'Acts as', 'Scopes', 'Today', 'Total', 'Last used', 'Status', '']" :key="h" :class="th">{{ __(h) }}</th></tr></thead>
      <tbody>
        <tr v-for="k in keys" :key="k.name" data-testid="api-key-row">
          <td :class="td">{{ k.title }}<div class="text-xs text-ink-gray-5">{{ k.name }}</div></td>
          <td :class="td">{{ k.user }}</td>
          <td :class="td">{{ k.scopes }}<div class="text-xs text-ink-gray-5">{{ k.rate_limit }} {{ __('calls per minute') }}</div></td>
          <td :class="td">{{ k.calls_today }}</td>
          <td :class="td">{{ k.calls_total }}</td>
          <td :class="td">{{ k.last_used ? fmtDate(k.last_used, true) : '-' }}</td>
          <td :class="td"><Badge :label="k.enabled ? __('On') : __('Off')" :theme="k.enabled ? 'green' : 'gray'" /></td>
          <td :class="td">
            <div class="flex flex-wrap gap-2">
              <Button size="sm" :label="k.enabled ? __('Turn off') : __('Turn on')" data-testid="api-toggle" @click="toggle(k)" />
              <Button size="sm" :label="__('Rotate')" data-testid="api-rotate" @click="rotate(k)" />
              <Button size="sm" :label="__('Usage')" data-testid="api-usage-btn" @click="showUsage(k)" />
            </div>
          </td>
        </tr>
      </tbody>
    </table>

    <div v-if="usage" class="mb-4 max-w-md" data-testid="api-usage">
      <h3 class="mb-1 font-semibold">{{ __('Last 30 days') }}: {{ usage.key }}</h3>
      <p v-if="!usage.rows.length" class="text-ink-gray-5">{{ __('No calls yet.') }}</p>
      <table v-else class="w-full border-collapse">
        <thead><tr><th v-for="h in ['Day', 'Calls', 'Refused']" :key="h" :class="th">{{ __(h) }}</th></tr></thead>
        <tbody><tr v-for="r in usage.rows" :key="r.day"><td :class="td">{{ r.day }}</td><td :class="td">{{ r.calls }}</td><td :class="td">{{ r.denied }}</td></tr></tbody>
      </table>
    </div>

    <form class="mb-6 grid max-w-3xl grid-cols-2 gap-3" data-testid="api-form" @submit.prevent="add">
      <FormControl v-model="form.title" type="text" :label="__('Name')" data-testid="api-title" />
      <FormControl v-model="form.user" type="text" :label="__('Acts as user (email)')" data-testid="api-user" />
      <div class="col-span-2">
        <p class="mb-1 text-sm text-ink-gray-5">{{ __('Scopes') }}</p>
        <label v-for="(text, scope) in scopes" :key="scope" class="mb-1 flex items-center gap-2">
          <input v-model="form.scopes" type="checkbox" :value="scope" :data-testid="`api-scope-${scope}`" />
          <span>{{ scope }} <span class="text-ink-gray-5">- {{ __(text) }}</span></span>
        </label>
      </div>
      <FormControl v-model="form.rate_limit" type="number" :label="__('Calls per minute')" data-testid="api-limit" />
      <FormControl v-model="form.expires_on" type="date" :label="__('Expires on (optional)')" data-testid="api-expires" />
      <div class="col-span-2"><Button type="submit" variant="solid" :label="__('Create key')" :disabled="!form.title || !form.user || !form.scopes.length" data-testid="api-add" /></div>
    </form>

    <p class="mb-6 max-w-3xl text-ink-gray-6" data-testid="api-docs">
      {{ __('Send the key in the X-Rental-Api-Key header.') }}
      <a class="text-ink-blue-3 underline" href="/api/method/frappe_rental.api.v1.openapi_spec" target="_blank" rel="noopener">{{ __('Open the API description (OpenAPI)') }}</a>
    </p>

    <h2 class="mb-1 text-base font-semibold">{{ __('Secrets and keys by age') }}</h2>
    <p class="mb-2 max-w-3xl text-ink-gray-6">{{ __('Change secrets from time to time. A red row is older than the limit in Rental Settings. For a key kept in Rental Settings: make the new key where it was issued, paste it into Rental Settings, and the change is recorded here.') }}</p>
    <table v-if="secrets.length" class="w-full max-w-4xl border-collapse" data-testid="api-secrets">
      <thead><tr><th v-for="h in ['Kind', 'Name', 'Last changed', 'Age (days)', '']" :key="h" :class="th">{{ __(h) }}</th></tr></thead>
      <tbody>
        <tr v-for="s in secrets" :key="s.kind + s.id" data-testid="api-secret-row">
          <td :class="td">{{ __(s.kind) }}</td>
          <td :class="td">{{ s.label || s.id }}</td>
          <td :class="td">{{ s.since ? fmtDate(s.since, true) : __('Not recorded') }}</td>
          <td :class="td"><Badge :label="s.age_days === null ? '-' : String(s.age_days)" :theme="s.due ? 'red' : 'green'" /></td>
          <td :class="td">
            <Button v-if="s.kind === 'Webhook'" size="sm" :label="__('New secret')" data-testid="api-new-webhook-secret" @click="rotateWebhook(s)" />
            <Button v-else-if="s.kind === 'Settings'" size="sm" :label="__('Mark as changed')" data-testid="api-mark" @click="mark(s)" />
          </td>
        </tr>
      </tbody>
    </table>
    <p v-else-if="loaded" class="text-ink-gray-5" data-testid="api-no-secrets">{{ __('No secrets stored yet.') }}</p>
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
const keys = ref([])
const scopes = ref({})
const secrets = ref([])
const usage = ref(null)
const issued = ref('')
const loaded = ref(false)
const error = ref('')
const form = reactive({ title: '', user: '', scopes: [], rate_limit: 60, expires_on: '' })
const errText = (e) => e.messages?.[0] || e.message || __('Something went wrong')

async function load() {
  const out = await api('api_keys.key_list')
  keys.value = out.keys
  scopes.value = out.scopes
  secrets.value = await api('api_keys.secret_status')
  loaded.value = true
}
async function run(fn) {
  error.value = ''
  try {
    await fn()
    await load()
  } catch (e) {
    error.value = errText(e)
  }
}
const add = () =>
  run(async () => {
    const out = await api('api_keys.save_key', {
      title: form.title,
      user: form.user,
      scopes: form.scopes.join(', '),
      rate_limit: form.rate_limit,
      expires_on: form.expires_on || undefined,
    })
    issued.value = out.token
    form.title = form.user = form.expires_on = ''
    form.scopes = []
  })
const toggle = (k) => run(() => api('api_keys.set_key_enabled', { name: k.name, enabled: k.enabled ? 0 : 1 }))
const rotate = (k) =>
  run(async () => {
    issued.value = (await api('api_keys.rotate_key', { name: k.name })).token
  })
const rotateWebhook = (s) =>
  run(async () => {
    issued.value = (await api('api_keys.rotate_webhook_secret', { name: s.id })).secret
  })
const mark = (s) => run(() => api('api_keys.mark_secret_rotated', { field: s.id }))
async function showUsage(k) {
  usage.value = { key: k.title, rows: await api('api_keys.key_usage', { name: k.name }) }
}
async function copy() {
  try {
    await navigator.clipboard.writeText(issued.value)
  } catch {
    /* clipboard may be blocked: the key stays visible to copy by hand */
  }
}
onMounted(() => load().catch((e) => (error.value = errText(e))))
</script>
