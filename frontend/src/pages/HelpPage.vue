<template>
  <PageHeader :title="__('Help')" icon="❓" :hint="__('Short guides in plain language. Search for what you want to do.')">
    <Button :label="__('Replay the tour')" data-testid="help-tour" @click="startTour" />
  </PageHeader>
  <div class="grid min-h-0 flex-1 overflow-auto lg:grid-cols-[320px_minmax(0,1fr)]" data-testid="help-page">
    <aside class="border-e p-3">
      <FormControl v-model="q" type="text" :placeholder="__('Search help')" class="mb-3" data-testid="help-search" @update:model-value="schedule" />
      <p v-if="loaded && !hits.length" class="text-ink-gray-5" data-testid="help-none">{{ __('Nothing found. Try other words.') }}</p>
      <button v-for="h in hits" :key="h.slug" class="mb-1 block w-full rounded px-2 py-1.5 text-start hover:bg-surface-gray-2" :class="{ 'bg-surface-gray-2': h.slug === current?.slug }" data-testid="help-hit" @click="open(h.slug)">
        <span class="font-medium">{{ h.title }}</span>
        <span class="block text-xs text-ink-gray-5">{{ h.snippet }}</span>
      </button>
    </aside>
    <section class="min-w-0 p-4" data-testid="help-article">
      <template v-if="current">
        <h2 class="mb-2 text-lg font-semibold">{{ current.title }}</h2>
        <p class="max-w-2xl whitespace-pre-line text-ink-gray-7">{{ current.body }}</p>
      </template>
      <p v-else class="text-ink-gray-5">{{ __('Pick an article, or search for what you want to do.') }}</p>
    </section>
  </div>
</template>

<script setup>
import { Button, FormControl } from 'frappe-ui'
import { onMounted, ref } from 'vue'
import PageHeader from '../components/PageHeader.vue'
import { api } from '../lib/api'
import { start as startTour } from '../lib/tour'
import { __ } from '../lib/translate'

const q = ref('')
const hits = ref([])
const current = ref(null)
const loaded = ref(false)
let timer

async function find() {
  hits.value = await api('help_center.search', { q: q.value })
  loaded.value = true
}
const schedule = () => {
  clearTimeout(timer)
  timer = setTimeout(find, 250)
}
async function open(slug) {
  current.value = await api('help_center.article', { slug })
}
onMounted(find)
</script>
