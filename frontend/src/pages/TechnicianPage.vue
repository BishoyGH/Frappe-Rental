<template>
  <PageHeader :title="__('My jobs')" />
  <div class="min-w-0 flex-1 overflow-auto px-3 py-3" data-testid="technician">
    <div v-if="error" class="mb-3 rounded bg-red-50 p-2.5 text-red-700" data-testid="tj-error">{{ error }}</div>
    <h2 class="mb-2 font-semibold">{{ __('Visits due') }}</h2>
    <p v-if="loaded && !jobs.visits.length" class="mb-3 text-ink-gray-5" data-testid="tj-no-visits">{{ __('No visits due.') }}</p>
    <div v-for="v in jobs.visits" :key="v.name" class="mb-2 rounded border p-3" data-testid="tj-visit">
      <div class="flex items-center justify-between">
        <span class="font-medium">{{ __(v.visit_type || 'Visit') }} · {{ v.contract }}</span>
        <Badge :label="v.overdue ? __('Overdue') : __(v.status)" :theme="v.overdue ? 'red' : 'gray'" />
      </div>
      <div class="text-sm text-ink-gray-5">{{ v.planned_date }}<span v-if="v.site"> · {{ v.site }}</span></div>
      <FormControl v-model="notes[v.name]" type="text" class="mt-2" :placeholder="__('Notes')" />
      <Button class="mt-2" size="md" variant="solid" :label="__('Mark visit done')" data-testid="tj-visit-done" @click="doneVisit(v)" />
    </div>

    <h2 class="mb-2 mt-4 font-semibold">{{ __('Tasks') }}</h2>
    <p v-if="loaded && !jobs.tasks.length" class="text-ink-gray-5" data-testid="tj-no-tasks">{{ __('No open tasks.') }}</p>
    <div v-for="t in jobs.tasks" :key="t.name" class="mb-2 rounded border p-3" data-testid="tj-task">
      <div class="flex items-center justify-between">
        <span class="font-medium">{{ t.rental_unit }} · {{ __(t.task_type) }}</span>
        <Badge :label="__(t.status)" theme="gray" />
      </div>
      <div class="text-sm text-ink-gray-5">
        <span v-if="t.due_by">{{ fmtDate(t.due_by, true) }} · </span>{{ __('{0} of {1} checks answered', [t.checks_done, t.checks_total]) }}
      </div>
      <div class="mt-2 flex flex-wrap gap-2">
        <router-link :to="{ name: 'Housekeeping' }" class="rounded border px-3 py-2 text-ink-gray-7">{{ __('Checklist') }}</router-link>
        <Button size="md" :label="open === t.name ? __('Hide files') : __('Photos and voice')" @click="open = open === t.name ? '' : t.name" />
        <Button size="md" variant="solid" :label="__('Mark done')" data-testid="tj-task-done" @click="doneTask(t)" />
      </div>
      <FilesPanel v-if="open === t.name" class="mt-2" doctype="Rental Housekeeping Task" :name="t.name" />
    </div>
  </div>
</template>

<script setup>
import { Badge, Button, FormControl } from 'frappe-ui'
import { onMounted, reactive, ref } from 'vue'
import FilesPanel from '../components/FilesPanel.vue'
import PageHeader from '../components/PageHeader.vue'
import { api } from '../lib/api'
import { fmtDate } from '../lib/format'
import { __ } from '../lib/translate'

const jobs = ref({ tasks: [], visits: [] })
const notes = reactive({})
const open = ref('')
const loaded = ref(false)
const error = ref('')
const errText = (e) => e.messages?.[0] || e.message || __('Something went wrong')

async function load() {
  try {
    jobs.value = await api('technician.my_jobs')
  } catch (e) {
    error.value = errText(e)
  }
  loaded.value = true
}
async function run(fn) {
  error.value = ''
  try { await fn(); await load() } catch (e) { error.value = errText(e) }
}
const doneVisit = (v) => run(() => api('contract.complete_visit', { name: v.contract, visit: v.name, notes: notes[v.name] || undefined }))
const doneTask = (t) => run(() => api('housekeeping.complete', { name: t.name }))
onMounted(load)
</script>
