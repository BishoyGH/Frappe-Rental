<template>
  <PageHeader :title="__('Bulk contracts')" />
  <div class="min-w-0 flex-1 overflow-auto px-4 py-3" data-testid="bulk-contracts">
    <p class="mb-3 max-w-3xl text-ink-gray-6">{{ __('Create one draft contract per customer from a terms template. Running it again skips customers that already have the contract.') }}</p>
    <div class="mb-3 flex max-w-3xl flex-wrap items-end gap-2">
      <FormControl v-model="f.template" type="select" :label="__('Terms template')" :options="templates" data-testid="bc-template" />
      <FormControl v-model="f.start" type="date" :label="__('Start')" data-testid="bc-start" />
      <FormControl v-model="f.end" type="date" :label="__('End (optional)')" data-testid="bc-end" />
    </div>
    <div class="mb-3 max-w-3xl">
      <FormControl v-model="search" :label="__('Find customers')" :placeholder="__('Type a name')" data-testid="bc-search" @update:model-value="find" />
      <div class="mt-1 flex flex-wrap gap-1">
        <button v-for="c in found" :key="c.name" class="rounded border px-2 py-0.5 text-sm hover:bg-surface-gray-1" data-testid="bc-add" @click="add(c.name)">+ {{ c.customer_name || c.name }}</button>
      </div>
      <div class="mt-2 flex flex-wrap gap-1" data-testid="bc-picked">
        <span v-for="c in picked" :key="c" class="rounded bg-surface-gray-2 px-2 py-0.5 text-sm">{{ c }} <button :aria-label="__('Remove')" @click="picked = picked.filter((x) => x !== c)">×</button></span>
      </div>
    </div>
    <Button variant="solid" :label="__('Create drafts')" :disabled="!f.template || !f.start || !picked.length" :loading="busy" data-testid="bc-go" @click="go" />
    <div v-if="error" class="mt-3 rounded bg-red-50 p-2.5 text-red-700" data-testid="bc-error">{{ error }}</div>
    <div v-if="result" class="mt-4 max-w-3xl" data-testid="bc-result">
      <p>{{ __('{0} created, {1} skipped, {2} failed', [result.created.length, result.skipped.length, result.errors.length]) }}</p>
      <router-link v-for="r in result.created" :key="r.contract" :to="{ name: 'ContractDetail', params: { name: r.contract } }" class="block py-0.5 text-ink-blue-3" data-testid="bc-created">{{ r.contract }} · {{ r.customer }}</router-link>
      <div v-for="r in result.skipped" :key="r.customer" class="py-0.5 text-ink-gray-5">{{ r.customer }}: {{ __('already has') }} {{ r.contract }}</div>
      <div v-for="r in result.errors" :key="r.customer" class="py-0.5 text-red-700">{{ r.customer }}: {{ r.error }}</div>
    </div>
  </div>
</template>

<script setup>
import { Button, FormControl } from 'frappe-ui'
import { onMounted, ref } from 'vue'
import PageHeader from '../components/PageHeader.vue'
import { api } from '../lib/api'
import { __ } from '../lib/translate'

const f = ref({ template: '', start: '', end: '' })
const templates = ref([{ label: '', value: '' }])
const search = ref('')
const found = ref([])
const picked = ref([])
const result = ref(null)
const busy = ref(false)
const error = ref('')
const errText = (e) => e.messages?.[0] || e.message || __('Something went wrong')

async function find() {
  if (search.value.length < 2) return (found.value = [])
  try {
    const r = await api('setup.get_records', { doctype: 'Customer', search: search.value, page_length: 8 })
    found.value = (r.rows || []).filter((c) => !picked.value.includes(c.name))
  } catch (e) {
    error.value = errText(e)
  }
}
function add(name) {
  picked.value.push(name)
  found.value = found.value.filter((c) => c.name !== name)
}
async function go() {
  busy.value = true
  error.value = ''
  try {
    result.value = await api('contract_ops.bulk_contracts', {
      terms_template: f.value.template,
      customers: JSON.stringify(picked.value),
      start_date: f.value.start,
      end_date: f.value.end || undefined,
    })
  } catch (e) {
    error.value = errText(e)
  } finally {
    busy.value = false
  }
}
onMounted(async () => {
  try {
    const t = await api('contract_ops.terms_template_list')
    templates.value = [{ label: '', value: '' }, ...t.map((x) => ({ label: x.name, value: x.name }))]
  } catch (e) {
    error.value = errText(e)
  }
})
</script>
