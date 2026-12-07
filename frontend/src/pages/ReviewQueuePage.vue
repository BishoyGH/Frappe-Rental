<template>
  <PageHeader :title="__('Review queue')" />
  <div class="min-w-0 flex-1 overflow-auto px-4 py-3" data-testid="review-queue">
    <p class="mb-3 max-w-3xl text-ink-gray-6">{{ __('Everything waiting for a manager in one place. Tick several and approve or reject them together.') }}</p>
    <div class="mb-3 flex flex-wrap items-end gap-2">
      <FormControl v-model="kind" type="select" :label="__('Show')" :options="kindOptions" data-testid="rq-kind" @update:model-value="load" />
      <FormControl v-model="note" type="text" :label="__('Note (needed to reject)')" data-testid="rq-note" />
      <Button variant="solid" :label="__('Approve selected')" :disabled="!picked.length || !canDecide" :loading="busy" data-testid="rq-approve" @click="decide(1)" />
      <Button :label="__('Reject selected')" :disabled="!picked.length || !canDecide" :loading="busy" data-testid="rq-reject" @click="decide(0)" />
    </div>
    <div v-if="hasRenewals" class="mb-3 flex flex-wrap items-end gap-2">
      <FormControl v-model="term" type="number" :label="__('Renewal term for selected (months)')" data-testid="rq-term" />
      <Button :label="__('Set term')" :disabled="!pickedRenewals.length || !term" :loading="busy" data-testid="rq-set-term" @click="setTerm" />
    </div>
    <div v-if="error" class="mb-3 rounded bg-red-50 p-2.5 text-red-700" data-testid="rq-error">{{ error }}</div>
    <div v-if="message" class="mb-3 rounded bg-green-50 p-2.5 text-green-800" data-testid="rq-message">{{ message }}</div>
    <ul v-if="failed.length" class="mb-3 rounded bg-red-50 p-2.5 text-red-700" data-testid="rq-failed">
      <li v-for="f in failed" :key="f.kind + f.name">{{ f.name }}: {{ f.error }}</li>
    </ul>
    <p v-if="loaded && !rows.length" class="text-ink-gray-5" data-testid="rq-empty">{{ __('Nothing is waiting for review.') }}</p>
    <table v-if="rows.length" class="w-full max-w-5xl border-collapse">
      <thead>
        <tr>
          <th :class="th"><input type="checkbox" :checked="all" :aria-label="__('Select all')" data-testid="rq-all" @change="toggleAll($event.target.checked)" /></th>
          <th v-for="h in ['What', 'Request', 'Contract', 'Asked by', 'Date']" :key="h" :class="th">{{ __(h) }}</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="r in rows" :key="key(r)" data-testid="rq-row">
          <td :class="td"><input v-model="selected[key(r)]" type="checkbox" :aria-label="r.name" data-testid="rq-pick" /></td>
          <td :class="td">{{ __(kindLabel[r.kind]) }}</td>
          <td :class="td">{{ r.summary }}<span v-if="r.kind === 'renewal' && r.note" class="block text-sm text-ink-gray-5">{{ r.note }}</span><a v-if="r.photo" :href="r.photo" target="_blank" rel="noopener" class="block text-sm text-ink-blue-3 hover:underline">{{ __('Photo of the meter') }}</a></td>
          <td :class="td"><router-link v-if="r.contract" :to="{ name: 'ContractDetail', params: { name: r.contract } }" class="text-ink-blue-3 hover:underline">{{ r.contract }}</router-link></td>
          <td :class="td">{{ r.by || '-' }}</td>
          <td :class="td">{{ fmtDate(r.when) }}</td>
        </tr>
      </tbody>
    </table>
  </div>
</template>

<script setup>
import { Button, FormControl } from 'frappe-ui'
import { computed, onMounted, reactive, ref } from 'vue'
import PageHeader from '../components/PageHeader.vue'
import { api } from '../lib/api'
import { fmtDate } from '../lib/format'
import { __ } from '../lib/translate'

const th = 'bg-surface-gray-1 px-2.5 py-1.5 text-start text-sm font-medium text-ink-gray-5'
const td = 'border-b px-2.5 py-2 align-top text-ink-gray-7'
const kindLabel = { amendment: 'Contract change', renewal: 'Renewal', meter: 'Meter reading', approval: 'Refund or discount' }
const kind = ref('')
const kindOptions = [{ label: __('Everything'), value: '' }, ...Object.entries(kindLabel).map(([value, label]) => ({ label: __(label), value }))]
const rows = ref([])
const canDecide = ref(false)
const selected = reactive({})
const note = ref('')
const term = ref('')
const busy = ref(false)
const loaded = ref(false)
const error = ref('')
const message = ref('')
const failed = ref([])
const errText = (e) => e.messages?.[0] || e.message || __('Something went wrong')

const key = (r) => `${r.kind}:${r.name}`
const picked = computed(() => rows.value.filter((r) => selected[key(r)]))
const pickedRenewals = computed(() => picked.value.filter((r) => r.kind === 'renewal'))
const hasRenewals = computed(() => rows.value.some((r) => r.kind === 'renewal'))
const all = computed(() => rows.value.length > 0 && picked.value.length === rows.value.length)
const toggleAll = (on) => rows.value.forEach((r) => (selected[key(r)] = on))

async function load() {
  try {
    const q = await api('review_queue.queue', { kind: kind.value || undefined })
    rows.value = q.rows
    canDecide.value = q.can_decide
    Object.keys(selected).forEach((k) => delete selected[k])
    loaded.value = true
  } catch (e) {
    error.value = errText(e)
  }
}
async function run(fn) {
  busy.value = true
  error.value = ''
  message.value = ''
  failed.value = []
  try {
    await fn()
    await load()
  } catch (e) {
    error.value = errText(e)
  } finally {
    busy.value = false
  }
}
const decide = (approve) =>
  run(async () => {
    const r = await api('review_queue.decide_many', {
      items: JSON.stringify(picked.value.map((x) => ({ kind: x.kind, name: x.name }))),
      approve,
      note: note.value || undefined,
    })
    failed.value = r.failed
    message.value = __('{0} decided', [r.done])
    note.value = ''
  })
const setTerm = () =>
  run(async () => {
    const r = await api('review_queue.set_renewal_term', { names: JSON.stringify(pickedRenewals.value.map((x) => x.name)), term_months: term.value })
    message.value = __('{0} updated', [r.updated])
  })
onMounted(load)
</script>
