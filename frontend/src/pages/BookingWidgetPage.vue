<template>
  <PageHeader :title="__('Booking widget')" icon="🧩" :hint="__('Put a booking form on your own website. Copy the code below into your page, and list your website so it is allowed to show the form.')" />
  <div class="min-w-0 flex-1 overflow-auto px-4 py-3" data-testid="widget-page">
    <div v-if="error" class="mb-3 rounded bg-red-50 p-2.5 text-red-700" data-testid="widget-error">{{ error }}</div>
    <div v-if="message" class="mb-3 rounded bg-green-50 p-2.5 text-green-800" data-testid="widget-message">{{ message }}</div>

    <div class="grid max-w-5xl gap-6 lg:grid-cols-2">
      <section class="space-y-3">
        <FormControl v-model="item" type="text" :label="__('Item code (leave empty to let guests choose)')" data-testid="widget-item" @change="load" />
        <div>
          <h2 class="mb-1 font-semibold">{{ __('1. Paste this on your website') }}</h2>
          <textarea readonly rows="3" :aria-label="__('Script snippet')" class="w-full rounded border-gray-300 font-mono text-xs" :value="snippet.script" data-testid="widget-script" />
          <Button size="sm" :label="copied === 'script' ? __('Copied') : __('Copy')" @click="copy('script')" />
          <p class="mt-1 text-sm text-ink-gray-5">{{ __('Or use a plain frame, if your site builder does not allow scripts:') }}</p>
          <textarea readonly rows="3" :aria-label="__('Iframe snippet')" class="w-full rounded border-gray-300 font-mono text-xs" :value="snippet.iframe" data-testid="widget-iframe" />
          <Button size="sm" :label="copied === 'iframe' ? __('Copied') : __('Copy')" @click="copy('iframe')" />
        </div>
        <form @submit.prevent="save">
          <h2 class="mb-1 font-semibold">{{ __('2. Which websites may show it?') }}</h2>
          <textarea v-model="origins" rows="3" class="w-full rounded border-gray-300" :placeholder="'https://www.example.com'" :disabled="!snippet.can_edit" :aria-label="__('Websites')" data-testid="widget-origins" />
          <p class="mb-2 text-sm text-ink-gray-5">{{ __('One address per line. Websites not listed here cannot show the form.') }}</p>
          <Button v-if="snippet.can_edit" type="submit" variant="solid" :loading="saving" :label="__('Save websites')" data-testid="widget-save" />
        </form>
      </section>
      <section>
        <h2 class="mb-1 font-semibold">{{ __('Preview') }}</h2>
        <iframe :src="previewSrc" :title="__('Preview')" class="h-[520px] w-full rounded border" data-testid="widget-preview" />
      </section>
    </div>
  </div>
</template>

<script setup>
import { Button, FormControl } from 'frappe-ui'
import { computed, onMounted, ref } from 'vue'
import PageHeader from '../components/PageHeader.vue'
import { api } from '../lib/api'
import { __ } from '../lib/translate'

const item = ref('')
const snippet = ref({ script: '', iframe: '', allowed_origins: [], can_edit: false })
const origins = ref('')
const error = ref('')
const message = ref('')
const saving = ref(false)
const copied = ref('')
const previewSrc = computed(() => `/rental/embed${item.value ? `?item=${encodeURIComponent(item.value)}` : ''}`)

async function load() {
  error.value = ''
  try {
    snippet.value = await api('embed.get', { item: item.value || undefined })
    origins.value = snippet.value.allowed_origins.join('\n')
  } catch (e) {
    error.value = e.messages?.[0] || e.message
  }
}
async function save() {
  saving.value = true
  error.value = message.value = ''
  try {
    snippet.value = { ...snippet.value, ...(await api('embed.save_origins', { origins: origins.value })) }
    origins.value = snippet.value.allowed_origins.join('\n')
    message.value = __('Saved')
  } catch (e) {
    error.value = e.messages?.[0] || e.message
  } finally {
    saving.value = false
  }
}
async function copy(which) {
  try {
    await navigator.clipboard.writeText(snippet.value[which])
    copied.value = which
  } catch {
    /* the text box can still be copied by hand */
  }
}
onMounted(load)
</script>
