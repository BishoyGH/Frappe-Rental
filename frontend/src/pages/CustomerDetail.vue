<template>
  <PageHeader :title="data ? data.customer.customer_name : __('Customer')" />
  <div class="min-w-0 flex-1 overflow-auto px-4 py-3" data-testid="customer360">
    <div v-if="error" class="mb-3 rounded bg-red-50 p-2.5 text-red-700" data-testid="c360-error">{{ error }}</div>
    <template v-if="data">
      <div class="mb-4 grid grid-cols-2 gap-3 md:grid-cols-4" data-testid="c360-summary">
        <div v-for="c in cards" :key="c.key" class="rounded border p-3">
          <div class="text-xs text-ink-gray-5">{{ c.label }}</div>
          <div class="text-xl font-semibold" :data-testid="`c360-${c.key}`">{{ c.value }}</div>
        </div>
      </div>
      <section class="mb-4 max-w-xl rounded border" data-testid="c360-settings">
        <h3 class="border-b px-3 py-2 font-medium">{{ __('Billing and messages') }}</h3>
        <div class="flex flex-wrap items-end gap-3 p-3">
          <FormControl v-model="prefs.invoice_batch" type="select" :label="__('Invoice batching')" :options="batchOptions" data-testid="c360-batch" />
          <FormControl v-model="prefs.notify_language" type="text" :label="__('Message language')" :placeholder="__('e.g. ar or en')" class="w-40" data-testid="c360-language" />
          <Button variant="solid" :label="__('Save')" :loading="saving" data-testid="c360-save" @click="savePrefs" />
          <span v-if="saved" class="text-ink-green-3" data-testid="c360-saved">{{ __('Saved') }}</span>
        </div>
        <p v-if="prefsError" class="px-3 pb-3 text-ink-red-4" data-testid="c360-prefs-error">{{ prefsError }}</p>
      </section>
      <CustomerRewards :customer="name" />
      <div class="grid gap-3 md:grid-cols-2">
        <section v-for="s in sections" :key="s.key" class="rounded border">
          <h3 class="border-b px-3 py-2 font-medium">{{ s.label }} ({{ data[s.key].length }})</h3>
          <p v-if="!data[s.key].length" class="px-3 py-2 text-ink-gray-5">{{ __('Nothing here') }}</p>
          <ul class="divide-y">
            <li v-for="row in data[s.key]" :key="row.name" class="px-3 py-2">
              <router-link v-if="s.link" :to="`${s.link}/${row.name}`" class="text-ink-blue-3 hover:underline">{{ row.name }}</router-link>
              <span v-else>{{ row.event }}</span>
              <span class="ml-2 text-ink-gray-6">{{ s.detail(row) }}</span>
            </li>
          </ul>
        </section>
      </div>
    </template>
  </div>
</template>

<script setup>
import { Button, FormControl } from 'frappe-ui'
import { computed, onMounted, reactive, ref } from 'vue'
import CustomerRewards from '../components/CustomerRewards.vue'
import PageHeader from '../components/PageHeader.vue'
import { api } from '../lib/api'
import { __ } from '../lib/translate'

const props = defineProps({ name: { type: String, required: true } })
const data = ref(null)
const error = ref('')
const cards = computed(() => [
  { key: 'bookings', label: __('Bookings'), value: data.value.summary.bookings },
  { key: 'value', label: __('Lifetime value'), value: data.value.summary.lifetime_value },
  { key: 'deposits', label: __('Deposits held'), value: data.value.summary.deposits_held },
  { key: 'outstanding', label: __('Outstanding'), value: data.value.summary.outstanding ?? '-' },
])
const sections = [
  { key: 'bookings', label: __('Bookings'), link: '/bookings', detail: (r) => `${r.status} · ${r.rental_type}` },
  { key: 'contracts', label: __('Contracts'), link: '/contracts', detail: (r) => `${r.status} · ${r.rental_type || ''}` },
  { key: 'deposits', label: __('Deposits'), link: null, detail: (r) => `${r.status} · ${r.balance_held}` },
  { key: 'timeline', label: __('Recent events'), link: null, detail: (r) => `${r.reference_name} · ${r.creation}` },
]
const prefs = reactive({ invoice_batch: '', notify_language: '' })
const batchOptions = [
  { label: __('Send each invoice separately'), value: '' },
  { label: __('Weekly (Mondays)'), value: 'Weekly' },
  { label: __('Monthly (1st)'), value: 'Monthly' },
]
const saving = ref(false)
const saved = ref(false)
const prefsError = ref('')

const applyPrefs = (r) => Object.assign(prefs, { invoice_batch: r.invoice_batch, notify_language: r.notify_language })

async function savePrefs() {
  saving.value = true
  saved.value = false
  prefsError.value = ''
  try {
    applyPrefs(await api('customer.save_settings', { customer: props.name, invoice_batch: prefs.invoice_batch, notify_language: prefs.notify_language }))
    saved.value = true
  } catch (e) {
    prefsError.value = e.messages?.[0] || e.message
  } finally {
    saving.value = false
  }
}

onMounted(async () => {
  try {
    data.value = await api('customer.overview', { customer: props.name })
    applyPrefs(await api('customer.get_settings', { customer: props.name }))
  } catch (e) {
    error.value = e.message
  }
})
</script>
