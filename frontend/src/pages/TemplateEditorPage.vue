<template>
  <PageHeader :title="__('Email templates')" />
  <div class="grid min-h-0 flex-1 overflow-auto lg:grid-cols-[260px_minmax(0,1fr)]" data-testid="tmpl-page">
    <aside class="border-e p-3">
      <button v-for="t in list" :key="t.name" class="mb-1 block w-full rounded px-2 py-1.5 text-start hover:bg-surface-gray-2" :class="{ 'bg-surface-gray-2 font-medium': t.name === current }" data-testid="tmpl-item" @click="open(t.name)">
        {{ t.name.replace('Rental: ', '') }}<span v-if="!t.enabled" class="ms-1 text-xs text-ink-gray-4">({{ __('off') }})</span>
      </button>
    </aside>
    <section class="min-w-0 p-4">
      <div v-if="error" class="mb-3 rounded bg-red-50 p-2.5 text-red-700" data-testid="tmpl-error">{{ error }}</div>
      <div v-if="note" class="mb-3 rounded bg-green-50 p-2.5 text-green-700" data-testid="tmpl-note">{{ note }}</div>
      <p v-if="!current" class="text-ink-gray-5">{{ __('Choose a template.') }}</p>
      <template v-else>
        <FormControl v-model="subject" type="text" :label="__('Subject')" class="mb-3" data-testid="tmpl-subject" @update:model-value="schedule" />
        <FormControl v-model="message" type="textarea" :rows="8" :label="__('Message')" class="mb-1" data-testid="tmpl-message" @update:model-value="schedule" />
        <p class="mb-3 text-xs text-ink-gray-5">{{ __('You can use {0}, {1} and {2}.', hint) }}</p>
        <label class="mb-3 flex items-center gap-2"><input v-model="enabled" type="checkbox" data-testid="tmpl-enabled" /> {{ __('Send this email automatically') }}</label>
        <div class="mb-4 flex gap-2">
          <Button variant="solid" :label="__('Save')" data-testid="tmpl-save" @click="save" />
          <Button :label="__('Send me a test')" data-testid="tmpl-test" @click="test" />
        </div>
        <h2 class="mb-1 text-base font-semibold">{{ __('Preview') }}</h2>
        <div v-if="preview?.error" class="rounded bg-red-50 p-2.5 text-red-700" data-testid="tmpl-preview-error">{{ preview.error }}</div>
        <div v-else-if="preview" class="rounded border p-3" data-testid="tmpl-preview">
          <p class="font-medium">{{ preview.subject }}</p>
          <div class="mt-2 whitespace-pre-wrap">{{ preview.message }}</div>
          <p v-if="preview.sample" class="mt-2 text-xs text-ink-gray-5">{{ __('Shown with made-up example data.') }}</p>
        </div>
      </template>
    </section>
  </div>
</template>

<script setup>
import { Button, FormControl } from 'frappe-ui'
import { onMounted, ref } from 'vue'
import PageHeader from '../components/PageHeader.vue'
import { api } from '../lib/api'
import { __ } from '../lib/translate'

const hint = ['{' + '{ doc.reference_name }' + '}', '{' + '{ doc.customer }' + '}', '{' + '{ doc.event }' + '}']
const list = ref([])
const current = ref('')
const subject = ref('')
const message = ref('')
const enabled = ref(false)
const preview = ref(null)
const error = ref('')
const note = ref('')
const errText = (e) => e.messages?.[0] || e.message || __('Something went wrong')
let timer

async function loadList() {
  try {
    list.value = await api('templates.list_templates')
  } catch (e) {
    error.value = errText(e)
  }
}
async function open(name) {
  error.value = ''
  note.value = ''
  const t = await api('templates.get_template', { name })
  current.value = name
  subject.value = t.subject
  message.value = t.message
  enabled.value = !!t.enabled
  await refresh()
}
async function refresh() {
  try {
    preview.value = await api('templates.preview_template', { name: current.value, subject: subject.value, message: message.value })
  } catch (e) {
    error.value = errText(e)
  }
}
function schedule() {
  clearTimeout(timer)
  timer = setTimeout(refresh, 300)
}
async function act(fn, text) {
  error.value = ''
  note.value = ''
  try {
    await fn()
    note.value = text
    await loadList()
  } catch (e) {
    error.value = errText(e)
  }
}
const save = () => act(() => api('templates.save_template', { name: current.value, subject: subject.value, message: message.value, enabled: enabled.value ? 1 : 0 }), __('Template saved'))
async function test() {
  error.value = ''
  note.value = ''
  try {
    const r = await api('templates.send_test', { name: current.value, subject: subject.value, message: message.value })
    note.value = __('Test sent to {0}', [r.sent_to])
  } catch (e) {
    error.value = errText(e)
  }
}
onMounted(loadList)
</script>
