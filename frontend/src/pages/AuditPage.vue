<template>
  <PageHeader :title="__('Audit trail')">
    <Button :label="__('Export CSV')" data-testid="audit-export" @click="exportCsv" />
  </PageHeader>
  <div class="min-w-0 flex-1 overflow-auto px-4 py-3" data-testid="audit">
    <div class="mb-3 flex flex-wrap items-end gap-2">
      <FormControl :aria-label="__('Document type')" v-model="filters.doctype" type="select" :options="doctypeOptions" data-testid="audit-doctype" />
      <FormControl v-model="filters.name" type="text" :placeholder="__('Document name')" data-testid="audit-name" />
      <FormControl :aria-label="__('From date')" v-model="filters.from_date" type="date" />
      <FormControl :aria-label="__('To date')" v-model="filters.to_date" type="date" />
      <Button :label="__('Search')" variant="solid" data-testid="audit-search" @click="load" />
    </div>
    <div v-if="error" class="mb-3 rounded bg-red-50 p-2.5 text-red-700" data-testid="audit-error">{{ error }}</div>
    <p v-if="loaded && !rows.length" class="text-ink-gray-5">{{ __('No changes found') }}</p>
    <table v-if="rows.length" class="w-full text-left text-sm">
      <thead>
        <tr class="border-b text-ink-gray-5">
          <th class="py-1.5 pr-3">{{ __('When') }}</th>
          <th class="pr-3">{{ __('User') }}</th>
          <th class="pr-3">{{ __('Document') }}</th>
          <th class="pr-3">{{ __('Field') }}</th>
          <th class="pr-3">{{ __('Before') }}</th>
          <th>{{ __('After') }}</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="(r, i) in rows" :key="i" class="border-b" data-testid="audit-row">
          <td class="py-1.5 pr-3">{{ r.at }}</td>
          <td class="pr-3">{{ r.user }}</td>
          <td class="pr-3">{{ r.doctype }} {{ r.name }}</td>
          <td class="pr-3">{{ r.field }}</td>
          <td class="pr-3">{{ r.old }}</td>
          <td>{{ r.new }}</td>
        </tr>
      </tbody>
    </table>
  </div>
</template>

<script setup>
import { Button, FormControl } from 'frappe-ui'
import { computed, onMounted, reactive, ref } from 'vue'
import PageHeader from '../components/PageHeader.vue'
import { api } from '../lib/api'
import { __ } from '../lib/translate'

const filters = reactive({ doctype: '', name: '', from_date: '', to_date: '' })
const rows = ref([])
const loaded = ref(false)
const error = ref('')
const kinds = ['Rental Booking', 'Rental Contract', 'Rental Damage Report', 'Rental Billable Event']
const doctypeOptions = computed(() => [{ label: __('All documents'), value: '' }, ...kinds.map((k) => ({ label: k, value: k }))])
const params = () => Object.fromEntries(Object.entries(filters).filter(([, v]) => v))

async function load() {
  error.value = ''
  try {
    rows.value = await api('audit.trail', params())
    loaded.value = true
  } catch (e) {
    error.value = e.message
  }
}
async function exportCsv() {
  try {
    const text = await api('audit.export', params())
    const link = document.createElement('a')
    link.href = URL.createObjectURL(new Blob([text], { type: 'text/csv' }))
    link.download = 'audit-trail.csv'
    link.click()
    URL.revokeObjectURL(link.href)
  } catch (e) {
    error.value = e.message
  }
}
onMounted(load)
</script>
