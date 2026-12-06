<template>
  <PageHeader :title="__('Template gallery')" icon="🧰" :hint="__('Start from a ready-made business. Each template sets up item types, a sample item with its price, and the sample units, so you can try bookings straight away.')" />
  <div class="min-w-0 flex-1 overflow-auto px-4 py-3" data-testid="gallery-page">
    <div v-if="error" class="mb-3 rounded bg-red-50 p-2.5 text-red-700" data-testid="gallery-error">{{ error }}</div>
    <div v-if="message" class="mb-3 rounded bg-green-50 p-2.5 text-green-800" data-testid="gallery-message">{{ message }}</div>
    <div class="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
      <article v-for="g in cards" :key="g.key" class="flex flex-col rounded border p-4" :data-testid="`gallery-${g.key}`">
        <div class="text-4xl" aria-hidden="true">{{ g.icon }}</div>
        <h2 class="mt-2 text-base font-semibold">{{ g.label }}</h2>
        <p class="mt-1 flex-1 text-ink-gray-7">{{ g.blurb }}</p>
        <div class="mt-2 text-xs text-ink-gray-5">{{ __('You get') }}: {{ g.items.join(', ') }}</div>
        <Button class="mt-3" variant="solid" :loading="busy === g.key" :label="__('Use this template')" :data-testid="`gallery-use-${g.key}`" @click="use(g)" />
      </article>
    </div>
  </div>
</template>

<script setup>
import { Button } from 'frappe-ui'
import { onMounted, ref } from 'vue'
import PageHeader from '../components/PageHeader.vue'
import { api } from '../lib/api'
import { __ } from '../lib/translate'

const cards = ref([])
const busy = ref('')
const error = ref('')
const message = ref('')

async function use(g) {
  busy.value = g.key
  error.value = message.value = ''
  try {
    const out = await api('setup.wizard_apply', { kind: g.key })
    message.value = out.items.length ? __('{0} is ready: {1} items created.', [g.label, out.items.length]) : __('{0} was already set up.', [g.label])
  } catch (e) {
    error.value = e.messages?.[0] || e.message
  } finally {
    busy.value = ''
  }
}
onMounted(async () => {
  try {
    cards.value = await api('setup.template_gallery')
  } catch (e) {
    error.value = e.messages?.[0] || e.message
  }
})
</script>
