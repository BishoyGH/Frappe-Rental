<template>
  <PageHeader :title="__('System status')" />
  <div class="min-w-0 flex-1 overflow-auto px-4 py-3" data-testid="system">
    <div class="mb-3 flex gap-2">
      <Button v-for="t in tabs" :key="t" :variant="tab === t ? 'solid' : 'subtle'" :label="__(labels[t])" :data-testid="`sys-tab-${t}`" @click="open(t)" />
    </div>
    <div v-if="error" class="mb-3 rounded bg-red-50 p-2.5 text-red-700" data-testid="sys-error">{{ error }}</div>

    <section v-if="tab === 'jobs' && jobs" data-testid="sys-jobs">
      <div class="mb-3 flex flex-wrap gap-3">
        <div v-for="c in jobCards" :key="c.key" class="min-w-32 rounded border px-3 py-2">
          <div class="text-sm text-ink-gray-5">{{ c.label }}</div>
          <div class="text-xl font-semibold" :data-testid="`sys-count-${c.key}`">{{ jobs[c.key] }}</div>
        </div>
      </div>
      <h2 class="mb-1 font-semibold">{{ __('Failed scheduled jobs') }}</h2>
      <p v-if="!jobs.failed_scheduled.length" class="mb-3 text-ink-gray-5" data-testid="sys-no-failed">{{ __('No failed scheduled jobs.') }}</p>
      <table v-else class="mb-4 w-full max-w-5xl border-collapse">
        <thead><tr><th v-for="h in ['Job', 'When', 'Error', '']" :key="h" :class="th">{{ __(h) }}</th></tr></thead>
        <tbody>
          <tr v-for="r in jobs.failed_scheduled" :key="r.log" data-testid="sys-failed-row">
            <td :class="td">{{ r.method || r.job_type }}</td>
            <td :class="td">{{ fmtDate(r.creation, true) }}</td>
            <td :class="td">{{ r.error }}</td>
            <td :class="td"><Button v-if="r.retryable" size="sm" :label="__('Retry now')" data-testid="sys-retry" @click="retry(r)" /></td>
          </tr>
        </tbody>
      </table>
      <h2 class="mb-1 font-semibold">{{ __('Failed queue jobs') }}</h2>
      <p v-if="!jobs.failed_jobs.length" class="text-ink-gray-5">{{ __('No failed queue jobs.') }}</p>
      <table v-else class="w-full max-w-5xl border-collapse">
        <thead><tr><th v-for="h in ['Job', 'Queue', 'When', 'Error']" :key="h" :class="th">{{ __(h) }}</th></tr></thead>
        <tbody>
          <tr v-for="r in jobs.failed_jobs" :key="r.name">
            <td :class="td">{{ r.job }}</td><td :class="td">{{ r.queue }}</td><td :class="td">{{ fmtDate(r.creation, true) }}</td><td :class="td">{{ r.error[0] }}</td>
          </tr>
        </tbody>
      </table>
    </section>

    <section v-if="tab === 'locks' && locks" data-testid="sys-locks">
      <p class="mb-2 text-ink-gray-5">{{ __('Waits of {0} ms or more on a unit while booking, plus deadlocks and lock timeouts. Last 7 days.', [locks.slow_ms]) }}</p>
      <div class="mb-3 flex flex-wrap gap-3">
        <div v-for="c in lockCards" :key="c.key" class="min-w-32 rounded border px-3 py-2">
          <div class="text-sm text-ink-gray-5">{{ c.label }}</div>
          <div class="text-xl font-semibold" :data-testid="`sys-lock-${c.key}`">{{ locks.totals[c.key] }}</div>
        </div>
      </div>
      <h2 class="mb-1 font-semibold">{{ __('Most contended units') }}</h2>
      <p v-if="!locks.top_units.length" class="text-ink-gray-5" data-testid="sys-no-locks">{{ __('No contention recorded.') }}</p>
      <ul v-else class="max-w-md">
        <li v-for="u in locks.top_units" :key="u.unit" class="flex justify-between border-b py-1" data-testid="sys-lock-unit">
          <router-link :to="{ name: 'Unit360', params: { name: u.unit } }" class="text-ink-blue-3 hover:underline">{{ u.unit }}</router-link><span>{{ u.count }}</span>
        </li>
      </ul>
    </section>

    <section v-if="tab === 'translations'" data-testid="sys-translations">
      <div class="mb-3 flex flex-wrap items-end gap-2">
        <FormControl v-model="lang" type="select" :label="__('Language')" :options="languages" @update:model-value="loadTranslations" />
        <FormControl v-model="search" type="text" :label="__('Search')" data-testid="tr-search" @keyup.enter="loadTranslations" />
      </div>
      <p v-if="report" class="mb-2" data-testid="tr-summary">{{ __('{0}% translated, {1} of {2} strings missing.', [report.translated_pct, report.missing_count, report.total]) }}</p>
      <p v-if="report && !report.missing.length" class="text-ink-gray-5" data-testid="tr-empty">{{ __('Nothing missing.') }}</p>
      <div v-for="m in report?.missing || []" :key="m" class="mb-1.5 flex max-w-4xl items-center gap-2" data-testid="tr-row">
        <span class="w-1/2 break-words text-sm">{{ m }}</span>
        <FormControl v-model="drafts[m]" type="text" class="flex-1" :placeholder="__('Translation')" />
        <Button size="sm" :label="__('Save')" :disabled="!drafts[m]" data-testid="tr-save" @click="saveTranslation(m)" />
      </div>
    </section>
  </div>
</template>

<script setup>
import { Button, FormControl } from 'frappe-ui'
import { onMounted, reactive, ref } from 'vue'
import PageHeader from '../components/PageHeader.vue'
import { api } from '../lib/api'
import { fmtDate } from '../lib/format'
import { __ } from '../lib/translate'

const th = 'bg-surface-gray-1 px-2.5 py-1.5 text-start text-sm font-medium text-ink-gray-5'
const td = 'border-b px-2.5 py-2 text-ink-gray-7'
const tabs = ['jobs', 'locks', 'translations']
const labels = { jobs: 'Background jobs', locks: 'Lock contention', translations: 'Translations' }
const jobCards = [
  { key: 'queued', label: __('Queued') },
  { key: 'started', label: __('Running') },
  { key: 'failed', label: __('Failed') },
]
const lockCards = [
  { key: 'waits', label: __('Slow waits') },
  { key: 'deadlocks', label: __('Deadlocks') },
  { key: 'timeouts', label: __('Timeouts') },
  { key: 'max_ms', label: __('Longest wait (ms)') },
]
const tab = ref('jobs')
const error = ref('')
const jobs = ref(null)
const locks = ref(null)
const report = ref(null)
const languages = ref([])
const lang = ref('')
const search = ref('')
const drafts = reactive({})
const errText = (e) => e.messages?.[0] || e.message || __('Something went wrong')

async function guard(fn) {
  error.value = ''
  try { await fn() } catch (e) { error.value = errText(e) }
}
const open = (t) => guard(async () => {
  tab.value = t
  if (t === 'jobs') jobs.value = await api('system.jobs')
  if (t === 'locks') locks.value = await api('system.locks', { days: 7 })
  if (t === 'translations') {
    if (!languages.value.length) {
      languages.value = (await api('system.translation_languages')).map((l) => ({ label: l, value: l }))
      lang.value = languages.value[0]?.value || ''
    }
    await loadTranslations()
  }
})
const loadTranslations = () => guard(async () => {
  if (lang.value) report.value = await api('system.translation_report', { language: lang.value, search: search.value || undefined })
})
const retry = (r) => guard(async () => {
  await api('system.retry_job', { job_type: r.job_type })
  jobs.value = await api('system.jobs')
})
const saveTranslation = (m) => guard(async () => {
  await api('system.save_translation', { language: lang.value, source: m, text: drafts[m] })
  delete drafts[m]
  await loadTranslations()
})
onMounted(() => open('jobs'))
</script>
