<template>
  <PageHeader :title="__('Clause library')" />
  <div class="min-w-0 flex-1 overflow-auto px-4 py-3" data-testid="clause-versions">
    <div v-if="error" class="mb-3 rounded bg-red-50 p-2.5 text-red-700" data-testid="cv-error">{{ error }}</div>
    <p v-if="loaded && !clauses.length" class="text-ink-gray-5" data-testid="cv-empty">{{ __('No clauses yet.') }}</p>
    <div class="grid max-w-5xl gap-6 md:grid-cols-[280px_1fr]">
      <ul class="divide-y rounded border">
        <li v-for="c in clauses" :key="c.name">
          <button class="flex w-full items-center justify-between px-3 py-2 text-start hover:bg-surface-gray-1" :class="current === c.name && 'bg-surface-gray-2'" data-testid="cv-clause" @click="pick(c)">
            <span>{{ c.title }}</span>
            <Badge :label="`v${c.version || 1}`" />
          </button>
        </li>
      </ul>
      <div v-if="current">
        <h3 class="mb-2 font-semibold">{{ __('Versions') }}</h3>
        <p v-if="!versions.length" class="text-ink-gray-5" data-testid="cv-no-versions">{{ __('No earlier versions: the text has not changed since it was created.') }}</p>
        <div v-else class="mb-3 flex items-end gap-3">
          <FormControl v-model="oldV" type="select" :label="__('From')" :options="options" data-testid="cv-old" @update:model-value="compare" />
          <FormControl v-model="newV" type="select" :label="__('To')" :options="options" data-testid="cv-new" @update:model-value="compare" />
        </div>
        <div v-if="diff" data-testid="cv-diff">
          <p v-if="diff.title_changed" class="mb-1 text-ink-gray-6">{{ __('The title changed.') }}</p>
          <p v-if="!diff.changed" class="text-ink-gray-5">{{ __('The text is the same in both versions.') }}</p>
          <div v-for="(d, i) in diff.diff" :key="i" class="px-2 py-0.5" :class="rowClass(d.op)" data-testid="cv-line">
            <span class="me-2 font-mono">{{ d.op === 'add' ? '+' : d.op === 'remove' ? '-' : ' ' }}</span>{{ d.text }}
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { Badge, FormControl } from 'frappe-ui'
import { computed, onMounted, ref } from 'vue'
import PageHeader from '../components/PageHeader.vue'
import { api } from '../lib/api'
import { __ } from '../lib/translate'

const clauses = ref([])
const loaded = ref(false)
const error = ref('')
const current = ref('')
const versions = ref([])
const oldV = ref('')
const newV = ref('')
const diff = ref(null)
const options = computed(() => versions.value.map((v) => ({ label: `v${v.version}`, value: String(v.version) })))
const errText = (e) => e.messages?.[0] || e.message || __('Something went wrong')
const rowClass = (op) => (op === 'add' ? 'bg-green-50 text-green-800' : op === 'remove' ? 'bg-red-50 text-red-800 line-through' : 'text-ink-gray-7')

async function pick(c) {
  current.value = c.name
  diff.value = null
  error.value = ''
  try {
    versions.value = await api('contract_ops.clause_versions_list', { clause: c.name })
    if (versions.value.length) {
      newV.value = String(versions.value[0].version)
      oldV.value = String(versions.value[Math.min(1, versions.value.length - 1)].version)
      await compare()
    }
  } catch (e) {
    error.value = errText(e)
  }
}
async function compare() {
  if (!oldV.value || !newV.value) return
  try {
    diff.value = await api('contract_ops.clause_compare', { clause: current.value, old: oldV.value, new: newV.value })
  } catch (e) {
    error.value = errText(e)
  }
}
onMounted(async () => {
  try {
    clauses.value = await api('contract_ops.clause_library')
    loaded.value = true
  } catch (e) {
    error.value = errText(e)
  }
})
</script>
