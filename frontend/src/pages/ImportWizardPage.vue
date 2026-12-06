<template>
  <PageHeader :title="__('Import data')" />
  <div class="min-w-0 flex-1 overflow-auto px-4 py-3" data-testid="import-page">
    <p class="mb-3 text-sm text-ink-gray-5">{{ __('Choose what to import and add a CSV file. Match its columns to ours, check the preview, then import.') }}</p>
    <div v-if="error" class="mb-3 rounded bg-red-50 p-2.5 text-red-700" data-testid="import-error">{{ error }}</div>
    <div class="mb-3 grid max-w-3xl grid-cols-2 items-end gap-3">
      <FormControl v-model="doctype" type="select" :label="__('Import into')" :options="doctypes" data-testid="import-doctype" />
      <input type="file" :aria-label="__('CSV file')" accept=".csv,text/csv" class="text-sm" data-testid="import-file" @change="onFile" />
    </div>
    <FormControl v-model="content" type="textarea" :rows="5" :label="__('Or paste CSV text')" class="mb-3 max-w-3xl" data-testid="import-text" />
    <Button variant="solid" :label="__('Check file')" :disabled="!content" :loading="busy" data-testid="import-check" @click="check()" />

    <template v-if="info">
      <h2 class="mb-1 mt-6 text-base font-semibold">{{ __('Match columns') }}</h2>
      <table class="mb-3 w-full max-w-3xl border-collapse">
        <thead><tr><th :class="th">{{ __('Column in your file') }}</th><th :class="th">{{ __('Import as') }}</th><th :class="th">{{ __('First row') }}</th></tr></thead>
        <tbody>
          <tr v-for="h in info.headers" :key="h" data-testid="map-row">
            <td :class="td">{{ h }}</td>
            <td :class="td"><FormControl :aria-label="__('Import this column as')" v-model="mapping[h]" type="select" :options="targetOptions" :data-testid="`map-${h}`" @update:model-value="recheck" /></td>
            <td :class="td">{{ info.sample[0]?.[h] }}</td>
          </tr>
        </tbody>
      </table>
      <div v-if="info.error" class="mb-3 rounded bg-red-50 p-2.5 text-red-700" data-testid="import-map-error">{{ info.error }}</div>
      <div v-else-if="info.result" class="mb-3 max-w-3xl rounded bg-surface-gray-1 p-3" data-testid="import-preview">
        <p class="font-medium">{{ __('Preview, nothing is saved yet') }}</p>
        <p>{{ __('{0} new, {1} updated, {2} unchanged, {3} with errors', [info.result.created.length, info.result.updated.length, info.result.unchanged.length, info.result.errors.length]) }}</p>
        <ul class="mt-1 list-disc ps-5 text-sm text-red-700"><li v-for="e in info.result.errors" :key="e.row">{{ __('Row {0}', [e.row]) }}: {{ e.error }}</li></ul>
      </div>
      <Button variant="solid" :label="__('Import')" :disabled="!info.result || !!info.error" :loading="busy" data-testid="import-run" @click="run" />
    </template>
    <div v-if="done" class="mt-4 rounded bg-green-50 p-3 text-green-700" data-testid="import-done">
      {{ __('Imported: {0} new, {1} updated, {2} unchanged, {3} with errors', [done.created.length, done.updated.length, done.unchanged.length, done.errors.length]) }}
    </div>
  </div>
</template>

<script setup>
import { Button, FormControl } from 'frappe-ui'
import { computed, reactive, ref } from 'vue'
import PageHeader from '../components/PageHeader.vue'
import { api } from '../lib/api'
import { __ } from '../lib/translate'

const th = 'bg-surface-gray-1 px-2.5 py-1.5 text-start text-sm font-medium text-ink-gray-5'
const td = 'border-b px-2.5 py-1.5 text-ink-gray-7'
const doctypes = [
  { label: __('Items'), value: 'Rental Item' },
  { label: __('Units'), value: 'Rental Unit' },
  { label: __('Customers'), value: 'Customer' },
]
const doctype = ref('Rental Item')
const content = ref('')
const info = ref(null)
const mapping = reactive({})
const done = ref(null)
const error = ref('')
const busy = ref(false)
const targetOptions = computed(() => [{ label: __('Skip this column'), value: '' }, ...(info.value?.targets || []).map((t) => ({ label: `${t.label} (${t.fieldname})`, value: t.fieldname }))])
const errText = (e) => e.messages?.[0] || e.message || __('Something went wrong')

function onFile(ev) {
  const file = ev.target.files?.[0]
  if (!file) return
  const reader = new FileReader()
  reader.onload = () => {
    content.value = String(reader.result || '')
    check()
  }
  reader.readAsText(file)
}
async function check(useMapping) {
  busy.value = true
  error.value = ''
  done.value = null
  try {
    const res = await api('setup.import_preview', { doctype: doctype.value, content: content.value, mapping: useMapping ? JSON.stringify({ ...mapping }) : undefined })
    info.value = res
    Object.assign(mapping, res.mapping)
  } catch (e) {
    error.value = errText(e)
  } finally {
    busy.value = false
  }
}
const recheck = () => check(true)
async function run() {
  busy.value = true
  error.value = ''
  try {
    done.value = await api('setup.import_mapped', { doctype: doctype.value, content: content.value, mapping: JSON.stringify({ ...mapping }) })
    info.value = null
  } catch (e) {
    error.value = errText(e)
  } finally {
    busy.value = false
  }
}
</script>
