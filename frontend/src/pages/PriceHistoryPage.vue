<template>
  <PageHeader :title="__('Price changes')" />
  <div class="min-w-0 flex-1 overflow-auto px-4 py-3" data-testid="price-history">
    <div class="mb-3 flex flex-wrap items-end gap-2">
      <FormControl :aria-label="__('Rate card')" v-model="card" type="select" :options="cardOptions" data-testid="ph-card" @update:model-value="load" />
    </div>
    <div v-if="error" class="mb-3 rounded bg-red-50 p-2.5 text-red-700" data-testid="ph-error">{{ error }}</div>
    <p v-if="loaded && !rows.length" class="text-ink-gray-5" data-testid="ph-empty">{{ __('No price changes yet') }}</p>
    <table v-if="rows.length" class="w-full text-left text-sm">
      <thead>
        <tr class="border-b text-ink-gray-5">
          <th class="py-1.5 pr-3">{{ __('When') }}</th>
          <th class="pr-3">{{ __('User') }}</th>
          <th class="pr-3">{{ __('Unit') }}</th>
          <th class="pr-3">{{ __('Field') }}</th>
          <th class="pr-3">{{ __('Before') }}</th>
          <th class="pr-3">{{ __('After') }}</th>
          <th></th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="r in rows" :key="r.name" class="border-b" data-testid="ph-row">
          <td class="py-1.5 pr-3">{{ r.at }}</td>
          <td class="pr-3">{{ r.user }}</td>
          <td class="pr-3">{{ r.time_unit }}</td>
          <td class="pr-3">{{ r.field }}</td>
          <td class="pr-3">{{ r.old_value }}</td>
          <td class="pr-3">{{ r.new_value }}</td>
          <td>
            <span v-if="r.reverted" class="text-ink-gray-5">{{ __('Rolled back') }}</span>
            <Button v-else :label="__('Roll back')" size="sm" data-testid="ph-rollback" @click="rollback(r)" />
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

const card = ref('')
const cards = ref([])
const rows = ref([])
const loaded = ref(false)
const error = ref('')
const cardOptions = computed(() => cards.value.map((c) => ({ label: c.card_name || c.name, value: c.name })))

async function load() {
  error.value = ''
  if (!card.value) return
  try {
    rows.value = await api('bulk_price.price_history', { rate_card: card.value })
    loaded.value = true
  } catch (e) {
    error.value = e.message
  }
}
async function rollback(r) {
  try {
    await api('bulk_price.rollback_price_change', { rate_card: card.value, change: r.name })
    await load()
  } catch (e) {
    error.value = e.message
  }
}
onMounted(async () => {
  try {
    cards.value = (await api('setup.get_records', { doctype: 'Rental Rate Card', page_length: 200 })).rows
    card.value = cards.value[0]?.name || ''
    loaded.value = !card.value
    await load()
  } catch (e) {
    error.value = e.message
  }
})
</script>
