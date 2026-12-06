<template>
  <PageHeader :title="__('Housekeeping')" />
  <div class="min-w-0 flex-1 overflow-auto px-4 py-3" data-testid="housekeeping">
    <div v-if="error" class="mb-3 rounded bg-red-50 p-2.5 text-red-700" data-testid="hk-error">{{ error }}</div>
    <p v-if="loaded && !tasks.length" class="text-ink-gray-5" data-testid="hk-empty">{{ __('No open tasks.') }}</p>
    <div class="grid max-w-5xl gap-3 md:grid-cols-2">
      <div v-for="t in tasks" :key="t.name" class="rounded border p-3" data-testid="hk-task">
        <div class="flex justify-between">
          <span class="font-medium">{{ t.rental_unit }} · {{ __(t.task_type) }}</span>
          <Badge :label="__(t.status)" :theme="t.status === 'In Progress' ? 'blue' : 'gray'" />
        </div>
        <div v-if="t.due_by" class="text-sm text-ink-gray-5">{{ fmtDate(t.due_by, true) }}</div>
        <div v-if="sheets[t.name]" class="mt-2">
          <div v-for="c in sheets[t.name].checks" :key="c.name" class="mb-2 border-t pt-2" data-testid="hk-check">
            <div class="flex items-center justify-between gap-2">
              <span>{{ c.item }}<span v-if="c.photo_required" class="text-xs text-ink-gray-5"> · {{ __('photo required') }}</span></span>
              <span class="flex gap-1">
                <Button size="sm" :variant="c.result === 'Pass' ? 'solid' : 'subtle'" :label="__('Pass')" data-testid="hk-pass" @click="answer(t, c, 'Pass')" />
                <Button size="sm" :variant="c.result === 'Fail' ? 'solid' : 'subtle'" theme="red" :label="__('Fail')" data-testid="hk-fail" @click="answer(t, c, 'Fail')" />
              </span>
            </div>
            <div class="mt-1 flex items-center gap-2 text-sm">
              <input type="file" :aria-label="__('Photo proof')" accept="image/*" capture="environment" :data-testid="`hk-photo-${c.name}`" @change="(e) => photo(t, c, e)" />
              <a v-if="c.photo" :href="c.photo" target="_blank" class="text-ink-blue-3 hover:underline">{{ __('Photo') }}</a>
            </div>
          </div>
          <p class="text-sm text-ink-gray-5" data-testid="hk-progress">{{ __('{0} of {1} checks answered', [sheets[t.name].done, sheets[t.name].total]) }}</p>
        </div>
        <div class="mt-2 flex gap-2">
          <Button size="sm" :label="sheets[t.name] ? __('Hide checklist') : __('Checklist')" data-testid="hk-open" @click="toggle(t)" />
          <Button size="sm" variant="solid" :label="__('Mark done')" data-testid="hk-done" @click="done(t)" />
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { Badge, Button } from 'frappe-ui'
import { onMounted, reactive, ref } from 'vue'
import PageHeader from '../components/PageHeader.vue'
import { api } from '../lib/api'
import { fmtDate } from '../lib/format'
import { __ } from '../lib/translate'

const tasks = ref([])
const sheets = reactive({})
const loaded = ref(false)
const error = ref('')
const errText = (e) => e.messages?.[0] || e.message || __('Something went wrong')

async function guard(fn) {
  error.value = ''
  try { await fn() } catch (e) { error.value = errText(e) }
}
const load = () => guard(async () => {
  tasks.value = await api('housekeeping.open_tasks')
  loaded.value = true
})
const toggle = (t) => guard(async () => {
  if (sheets[t.name]) delete sheets[t.name]
  else sheets[t.name] = await api('housekeeping.checklist', { name: t.name })
})
const answer = (t, c, result) => guard(async () => {
  sheets[t.name] = await api('housekeeping.record_check', { name: t.name, check: c.name, result })
})
const photo = (t, c, e) => {
  const file = e.target.files?.[0]
  if (!file) return
  const reader = new FileReader()
  reader.onload = () => guard(async () => {
    sheets[t.name] = await api('housekeeping.record_check', { name: t.name, check: c.name, result: c.result === 'Pending' ? 'Pass' : c.result, photo: reader.result })
  })
  reader.readAsDataURL(file)
}
const done = (t) => guard(async () => {
  await api('housekeeping.complete', { name: t.name })
  delete sheets[t.name]
  await load()
})
onMounted(load)
</script>
