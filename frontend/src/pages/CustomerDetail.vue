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
import { computed, onMounted, ref } from 'vue'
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
onMounted(async () => {
  try {
    data.value = await api('customer.overview', { customer: props.name })
  } catch (e) {
    error.value = e.message
  }
})
</script>
