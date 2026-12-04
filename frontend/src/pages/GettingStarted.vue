<template>
  <PageHeader :title="__('Getting started')" />
  <div class="min-w-0 flex-1 overflow-auto px-4 py-3">
    <div v-if="error" class="mb-3 rounded bg-red-50 p-2.5 text-red-700" data-testid="gs-error">{{ error }}</div>
    <template v-if="data">
      <h2 class="mb-1 text-base font-semibold">{{ data.title }}</h2>
      <p class="mb-3 text-ink-gray-6" data-testid="gs-progress">
        {{ __('{0} of {1} steps done', [data.done, data.total]) }}
      </p>
      <p v-if="data.total && data.done === data.total" class="mb-3 rounded bg-green-50 p-2.5 text-green-800" data-testid="gs-complete">
        {{ __('The Rental module is all set up!') }}
      </p>
      <ol class="max-w-xl divide-y rounded border" data-testid="gs-steps">
        <li v-for="s in data.steps" :key="s.name" class="flex items-center gap-3 px-3 py-2.5" data-testid="gs-step">
          <span
            class="grid h-5 w-5 place-items-center rounded-full border text-xs"
            :class="s.done ? 'border-green-600 bg-green-600 text-white' : 'text-ink-gray-5'"
          >{{ s.done ? '✓' : '' }}</span>
          <span class="flex-1" :class="s.done ? 'text-ink-gray-5 line-through' : ''">{{ s.title }}</span>
          <a v-if="!s.done" :href="newUrl(s.doctype)" class="text-ink-blue-3 hover:underline">{{ __('Start') }}</a>
        </li>
      </ol>
      <section class="mt-6 max-w-xl rounded border p-3" data-testid="wizard">
        <h3 class="mb-1 font-semibold">{{ __('Quick start by business type') }}</h3>
        <p class="mb-2 text-ink-gray-6">{{ __('Installs the matching item types and one sample item for each. Safe to run again.') }}</p>
        <div class="flex flex-wrap gap-2">
          <Button v-for="o in kinds" :key="o.key" :label="o.label" :loading="busy === o.key" :data-testid="`wizard-${o.key}`" @click="run(o.key)" />
        </div>
        <p v-if="result" class="mt-2 text-green-800" data-testid="wizard-result">{{ result }}</p>
        <div v-if="sample && sample.items" class="mt-3 border-t pt-2" data-testid="sample-data">
          <p class="mb-1 text-ink-gray-6">{{ __('{0} sample items and {1} sample units exist.', [sample.items, sample.units]) }}</p>
          <Button :label="__('Clear sample data')" data-testid="sample-clear" @click="clearSample" />
        </div>
      </section>
    </template>
  </div>
</template>

<script setup>
import { Button } from 'frappe-ui'
import { onMounted, ref } from 'vue'
import PageHeader from '../components/PageHeader.vue'
import { api } from '../lib/api'
import { __ } from '../lib/translate'

const data = ref(null)
const error = ref('')
const kinds = ref([])
const busy = ref('')
const result = ref('')
const sample = ref(null)
async function clearSample() {
  try {
    const out = await api('setup.clear_sample_data')
    result.value = __('Removed {0} sample items; {1} kept because they are in use', [out.items.length, out.kept.length])
    sample.value = await api('setup.sample_data_preview')
    data.value = await api('alerts.onboarding')
  } catch (e) {
    error.value = e.message
  }
}
async function run(key) {
  busy.value = key
  result.value = ''
  try {
    const out = await api('setup.wizard_apply', { kind: key })
    result.value = __('Created {0} items and {1} units', [out.items.length, out.units.length])
    data.value = await api('alerts.onboarding')
    sample.value = await api('setup.sample_data_preview')
  } catch (e) {
    error.value = e.message
  } finally {
    busy.value = ''
  }
}
const newUrl = (dt) => `/app/${dt.toLowerCase().replaceAll(' ', '-')}/new`
onMounted(async () => {
  try {
    data.value = await api('alerts.onboarding')
    kinds.value = await api('setup.wizard_options')
    sample.value = await api('setup.sample_data_preview')
  } catch (e) {
    error.value = e.message
  }
})
</script>
