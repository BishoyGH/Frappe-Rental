<template>
  <PageHeader :title="__('Report builder')">
    <Button :label="__('Export CSV')" :disabled="!result" data-testid="rb-export" @click="exportCsv" />
  </PageHeader>
  <div class="min-w-0 flex-1 overflow-auto px-4 py-3" data-testid="report-builder">
    <div v-if="error" class="mb-3 rounded bg-red-50 p-2.5 text-red-700" data-testid="rb-error">{{ error }}</div>
    <div v-if="current" class="mb-3 flex flex-wrap items-end gap-2">
      <FormControl :aria-label="__('Source')" v-model="doctype" type="select" :options="sourceOptions" data-testid="rb-source" />
      <FormControl :aria-label="__('Group by')" v-model="groupBy" type="select" :options="groupOptions" data-testid="rb-group" />
      <FormControl :aria-label="__('Period')" v-if="groupBy && isDate" v-model="period" type="select" :options="periodOptions" />
      <FormControl :aria-label="__('Filter field')" v-model="filterField" type="select" :options="filterOptions" />
      <FormControl v-model="filterValue" type="text" :placeholder="__('Equals')" />
      <Button :label="__('Run')" variant="solid" data-testid="rb-run" @click="run" />
    </div>
    <div v-if="current && groupBy && current.measures.length" class="mb-3 flex flex-wrap gap-3">
      <label v-for="m in current.measures" :key="m" class="flex items-center gap-1">
        <input v-model="picked" type="checkbox" :value="m" /> {{ m }}
      </label>
    </div>
    <p v-if="result && result.truncated" class="mb-2 text-orange-700">{{ __('Showing the first rows only. Add a filter.') }}</p>
    <table v-if="result && result.rows.length" class="w-full text-left text-sm" data-testid="rb-table">
      <thead>
        <tr class="border-b text-ink-gray-5">
          <th v-for="c in result.columns" :key="c" class="py-1.5 pr-3">{{ c }}</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="(r, i) in result.rows" :key="i" class="border-b" data-testid="rb-row">
          <td v-for="c in result.columns" :key="c" class="py-1.5 pr-3">{{ r[c] }}</td>
        </tr>
      </tbody>
    </table>
    <p v-else-if="result" class="text-ink-gray-5">{{ __('No rows') }}</p>
  </div>
</template>

<script setup>
import { Button, FormControl } from 'frappe-ui'
import { computed, onMounted, ref } from 'vue'
import PageHeader from '../components/PageHeader.vue'
import { api } from '../lib/api'
import { __ } from '../lib/translate'

const sources = ref([])
const doctype = ref('')
const groupBy = ref('')
const period = ref('')
const picked = ref([])
const filterField = ref('')
const filterValue = ref('')
const result = ref(null)
const error = ref('')

const current = computed(() => sources.value.find((s) => s.doctype === doctype.value))
const sourceOptions = computed(() => sources.value.map((s) => ({ label: s.doctype, value: s.doctype })))
const groupOptions = computed(() => [{ label: __('No grouping'), value: '' }, ...(current.value?.group_by || []).map((g) => ({ label: g, value: g }))])
const filterOptions = computed(() => [{ label: __('No filter'), value: '' }, ...(current.value?.columns || []).map((g) => ({ label: g, value: g }))])
const periodOptions = [{ label: __('As is'), value: '' }, { label: __('By day'), value: 'day' }, { label: __('By month'), value: 'month' }]
const isDate = computed(() => /(_datetime|_date|_on)$/.test(groupBy.value))

const params = () => ({
  doctype: doctype.value,
  group_by: groupBy.value || undefined,
  period: groupBy.value && isDate.value ? period.value || undefined : undefined,
  measures: groupBy.value ? JSON.stringify(picked.value) : undefined,
  filters: filterField.value && filterValue.value ? JSON.stringify([{ field: filterField.value, value: filterValue.value }]) : undefined,
})
async function run() {
  error.value = ''
  try {
    result.value = await api('report_builder.run', params())
  } catch (e) {
    error.value = e.message
  }
}
async function exportCsv() {
  try {
    const text = await api('report_builder.export', params())
    const link = document.createElement('a')
    link.href = URL.createObjectURL(new Blob([text], { type: 'text/csv' }))
    link.download = 'report.csv'
    link.click()
    URL.revokeObjectURL(link.href)
  } catch (e) {
    error.value = e.message
  }
}
onMounted(async () => {
  try {
    sources.value = await api('report_builder.sources')
    doctype.value = sources.value[0]?.doctype || ''
  } catch (e) {
    error.value = e.message
  }
})
</script>
