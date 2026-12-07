<template>
  <PageHeader :title="__('Cleaning')" icon="🧹" :hint="__('Cleaning visits for your clients. Add a crew, add each site with its area, visit pattern and rate, then plan the visits. Finish a visit with the hours and supplies used, ask the client to score it, and bill the month.')" />
  <div class="min-w-0 flex-1 overflow-auto px-4 py-3" data-testid="cleaning">
    <div class="mb-3 flex flex-wrap gap-2" role="tablist">
      <Button v-for="t in tabs" :key="t.id" :label="t.label" :variant="tab === t.id ? 'solid' : 'subtle'" :data-testid="'cl-tab-' + t.id" @click="tab = t.id" />
    </div>
    <div v-if="error" class="mb-3 rounded bg-red-50 p-2.5 text-red-700" data-testid="cl-error">{{ error }}</div>
    <div v-if="message" class="mb-3 rounded bg-green-50 p-2.5 text-green-800" data-testid="cl-message">{{ message }}</div>

    <!-- Today -->
    <section v-if="tab === 'today'" data-testid="cl-today">
      <div class="mb-3 flex flex-wrap items-end gap-2">
        <FormControl v-model="day" type="date" :label="__('Day')" data-testid="cl-day" @change="load" />
      </div>
      <div v-if="overview.missed.length" class="mb-3 rounded border border-red-300 bg-red-50 p-2.5" data-testid="cl-missed">
        <b>{{ __('Missed visits') }}</b>
        <div v-for="v in overview.missed" :key="v.name">{{ v.site_name }} · {{ fmtDate(v.visit_date) }}</div>
      </div>
      <div v-if="overview.low_scores.length" class="mb-3 rounded border border-amber-300 bg-amber-50 p-2.5" data-testid="cl-low">
        <b>{{ __('Low scores') }}</b>
        <div v-for="v in overview.low_scores" :key="v.name">{{ v.site_name }} · {{ fmtDate(v.visit_date) }} · {{ v.score }}/5</div>
      </div>
      <p v-if="loaded && !overview.today.length" class="text-ink-gray-5" data-testid="cl-empty">{{ __('No visits on this day. Plan visits in the Sites tab.') }}</p>
      <div v-for="v in overview.today" :key="v.name" class="mb-3 rounded border p-3" data-testid="cl-visit">
        <div class="flex flex-wrap items-center gap-2">
          <span class="min-w-40 flex-1 font-semibold">{{ v.site_name }}<span class="ms-2 text-sm font-normal text-ink-gray-5">{{ __(v.kind) }}</span></span>
          <Badge :label="__(v.status)" :theme="v.status === 'Done' ? 'green' : v.status === 'Missed' ? 'red' : 'gray'" />
          <Badge v-if="v.score" :label="v.score + ' / 5'" :theme="v.score <= 2 ? 'red' : 'green'" />
        </div>
        <ul v-if="v.checklist" class="my-1 ms-5 list-disc text-sm text-ink-gray-6">
          <li v-for="(line, i) in v.checklist.split('\n')" :key="i">{{ line }}</li>
        </ul>
        <div v-if="v.status === 'Planned' || v.status === 'Missed'" class="mt-1 flex flex-wrap items-end gap-2">
          <FormControl v-model="work[v.name].hours" type="number" :label="__('Hours worked')" data-testid="cl-hours" />
          <FormControl v-model="work[v.name].item" :label="__('Supply or machine')" :placeholder="__('Soap, scrubber')" data-testid="cl-item" />
          <FormControl v-model="work[v.name].stock" :label="__('Stock item (optional)')" :placeholder="__('Item code')" data-testid="cl-stock" />
          <FormControl v-model="work[v.name].quantity" type="number" :label="__('Quantity or hours')" />
          <FormControl v-model="work[v.name].unit_cost" type="number" :label="__('Unit cost')" />
          <Button :label="__('Finish visit')" variant="solid" data-testid="cl-finish" @click="finish(v)" />
        </div>
        <div v-if="v.status === 'Done' && !v.score" class="mt-1 flex flex-wrap items-end gap-2">
          <FormControl v-model="work[v.name].score" type="select" :label="__('Quality score')" :options="scores" data-testid="cl-score" />
          <FormControl v-model="work[v.name].note" :label="__('Note')" />
          <Button :label="__('Save score')" data-testid="cl-score-save" @click="rate(v)" />
        </div>
        <div v-if="v.status === 'Done'" class="mt-1 text-sm text-ink-gray-5">{{ v.hours }} {{ __('hours') }} · {{ __('Supplies and machines') }}: {{ v.supplies_cost }}</div>
      </div>
    </section>

    <!-- Sites -->
    <section v-if="tab === 'sites'" data-testid="cl-sites">
      <div class="mb-4 flex flex-wrap items-end gap-2 rounded border p-3" data-testid="cl-new-site">
        <FormControl v-model="ns.site_name" :label="__('Site')" data-testid="cl-s-name" />
        <FormControl v-model="ns.contract" :label="__('Contract')" placeholder="RC-2026-00001" />
        <FormControl v-model="ns.crew" type="select" :label="__('Crew')" :options="crewOptions" />
        <FormControl v-model="ns.area_sqm" type="number" :label="__('Area (square metres)')" data-testid="cl-s-area" />
        <FormControl v-model="ns.frequency" type="select" :label="__('Frequency')" :options="frequencies" data-testid="cl-s-freq" />
        <FormControl v-if="ns.frequency === 'Weekly'" v-model="ns.weekdays" :label="__('Weekdays')" placeholder="Mon,Wed" data-testid="cl-s-days" />
        <FormControl v-if="ns.frequency === 'Monthly'" v-model="ns.day_of_month" type="number" :label="__('Day of month')" />
        <FormControl v-model="ns.billing_basis" type="select" :label="__('Billing basis')" :options="bases" data-testid="cl-s-basis" />
        <FormControl v-model="ns.rate" type="number" :label="__('Rate')" data-testid="cl-s-rate" />
        <FormControl v-model="ns.extra_visit_rate" type="number" :label="__('Extra visit')" />
        <FormControl v-model="ns.deep_clean_rate" type="number" :label="__('Deep clean')" />
        <FormControl v-model="ns.checklist" :label="__('Checklist (one line per task)')" />
        <Button :label="__('Add site')" variant="solid" :loading="busy" data-testid="cl-s-save" @click="addSite" />
      </div>
      <table v-if="sites.length" class="w-full max-w-5xl border-collapse">
        <thead><tr><th v-for="h in ['Site', 'Crew', 'Area (m2)', 'Visits', 'Billing', '']" :key="h" :class="th">{{ __(h) }}</th></tr></thead>
        <tbody>
          <tr v-for="s in sites" :key="s.name" data-testid="cl-site-row">
            <td :class="td">{{ s.site_name }}<span class="block text-sm text-ink-gray-5">{{ s.contract || '-' }}</span></td>
            <td :class="td">{{ crewName(s.crew) }}</td>
            <td :class="td">{{ s.area_sqm || '-' }}</td>
            <td :class="td">{{ __(s.frequency) }}<span v-if="s.weekdays"> · {{ s.weekdays }}</span></td>
            <td :class="td">{{ s.rate }} {{ __(s.billing_basis) }}</td>
            <td :class="td"><Button :label="__('Plan 14 days')" size="sm" data-testid="cl-plan" @click="plan(s)" /></td>
          </tr>
        </tbody>
      </table>
    </section>

    <!-- Crews -->
    <section v-if="tab === 'crews'" data-testid="cl-crews">
      <div class="mb-4 flex flex-wrap items-end gap-2 rounded border p-3" data-testid="cl-new-crew">
        <FormControl v-model="nc.crew_name" :label="__('Crew name')" data-testid="cl-c-name" />
        <FormControl v-model="nc.supervisor" :label="__('Supervisor')" data-testid="cl-c-sup" />
        <FormControl v-model="nc.members" :label="__('Members (separate with commas)')" data-testid="cl-c-members" />
        <Button :label="__('Add crew')" variant="solid" :loading="busy" data-testid="cl-c-save" @click="addCrew" />
      </div>
      <div v-for="c in crews" :key="c.name" class="mb-2 rounded border p-2.5" data-testid="cl-crew-row">
        <b>{{ c.crew_name }}</b><span v-if="c.supervisor" class="ms-2 text-sm text-ink-gray-5">{{ __('Supervisor') }}: {{ c.supervisor }}</span>
        <div class="text-sm text-ink-gray-6">{{ c.members.map((m) => m.member_name).join(', ') || '-' }}</div>
      </div>
    </section>

    <!-- Quality -->
    <section v-if="tab === 'quality'" data-testid="cl-quality">
      <p v-if="loaded && !quality.length" class="text-ink-gray-5">{{ __('No visits yet.') }}</p>
      <table v-if="quality.length" class="w-full max-w-5xl border-collapse">
        <thead><tr><th v-for="h in ['Site', 'Month', 'Visits', 'Done', 'Missed', 'Average score', 'Complaints', 'Supplies and machines']" :key="h" :class="th">{{ __(h) }}</th></tr></thead>
        <tbody>
          <tr v-for="(q, i) in quality" :key="i" data-testid="cl-quality-row">
            <td :class="td">{{ q.site_name }}</td><td :class="td">{{ q.month }}</td><td :class="td">{{ q.visits }}</td><td :class="td">{{ q.done }}</td><td :class="td">{{ q.missed }}</td>
            <td :class="td">{{ q.avg_score ?? '-' }}</td><td :class="td">{{ q.complaints }}</td><td :class="td">{{ q.supplies_cost }}</td>
          </tr>
        </tbody>
      </table>
    </section>

    <!-- Billing -->
    <section v-if="tab === 'billing'" data-testid="cl-billing">
      <p class="mb-2 text-ink-gray-5">{{ __('A finished month is billed once on the contract of the site: the monthly rate, the rate per square metre, or the hours worked, plus extra visits and deep cleans.') }}</p>
      <div class="mb-3 flex flex-wrap items-end gap-2 rounded border p-3">
        <FormControl v-model="bill.site" type="select" :label="__('Site')" :options="siteOptions" data-testid="cl-b-site" />
        <FormControl v-model="bill.start" type="date" :label="__('From')" data-testid="cl-b-start" />
        <FormControl v-model="bill.end" type="date" :label="__('To')" data-testid="cl-b-end" />
        <Button :label="__('Preview')" data-testid="cl-b-preview" @click="previewBill" />
        <Button :label="__('Bill this period')" variant="solid" :loading="busy" data-testid="cl-b-go" @click="billPeriod" />
      </div>
      <div v-if="preview" class="mb-3 max-w-xl rounded border p-3" data-testid="cl-b-result">
        <div class="flex justify-between"><span>{{ __('Regular') }}</span><b>{{ preview.regular }}</b></div>
        <div class="flex justify-between"><span>{{ __('Extra visits') }}</span><b>{{ preview.extra }}</b></div>
        <div class="flex justify-between"><span>{{ __('Deep cleans') }}</span><b>{{ preview.deep }}</b></div>
        <div class="mt-1 flex justify-between border-t pt-1 text-lg"><span>{{ __('Net to bill') }}</span><b data-testid="cl-b-net">{{ preview.net }}</b></div>
        <div class="flex justify-between text-sm text-ink-gray-5"><span>{{ __('Supplies and machines') }}</span><span>{{ preview.supplies_cost }}</span></div>
        <div class="flex justify-between text-sm text-ink-gray-5"><span>{{ __('Margin before wages') }}</span><span>{{ preview.margin }}</span></div>
      </div>
      <table v-if="history.length" class="w-full max-w-4xl border-collapse">
        <thead><tr><th v-for="h in ['From', 'To', 'Regular', 'Extra visits', 'Deep cleans', 'Net to bill']" :key="h" :class="th">{{ __(h) }}</th></tr></thead>
        <tbody>
          <tr v-for="h in history" :key="h.name">
            <td :class="td">{{ fmtDate(h.period_start) }}</td><td :class="td">{{ fmtDate(h.period_end) }}</td><td :class="td">{{ h.regular_amount }}</td><td :class="td">{{ h.extra_amount }}</td><td :class="td">{{ h.deep_amount }}</td><td :class="td">{{ h.net_amount }}</td>
          </tr>
        </tbody>
      </table>
    </section>
  </div>
</template>

<script setup>
import { Badge, Button, FormControl } from 'frappe-ui'
import { computed, onMounted, reactive, ref } from 'vue'
import PageHeader from '../components/PageHeader.vue'
import { api } from '../lib/api'
import { fmtDate } from '../lib/format'
import { __ } from '../lib/translate'

const th = 'bg-surface-gray-1 px-2.5 py-1.5 text-start text-sm font-medium text-ink-gray-5'
const td = 'border-b px-2.5 py-2 text-ink-gray-7'
const tabs = [
  { id: 'today', label: __('Today') },
  { id: 'sites', label: __('Sites') },
  { id: 'crews', label: __('Crews') },
  { id: 'quality', label: __('Quality') },
  { id: 'billing', label: __('Billing') },
]
const frequencies = ['Daily', 'Weekly', 'Monthly'].map((r) => ({ label: __(r), value: r }))
const bases = ['Per site', 'Per square metre', 'Per hour'].map((r) => ({ label: __(r), value: r }))
const scores = [{ label: __('Choose'), value: '' }, ...[5, 4, 3, 2, 1].map((n) => ({ label: String(n), value: String(n) }))]
const tab = ref('today')
const day = ref('')
const overview = ref({ today: [], missed: [], low_scores: [] })
const sites = ref([])
const crews = ref([])
const quality = ref([])
const history = ref([])
const preview = ref(null)
const loaded = ref(false)
const busy = ref(false)
const error = ref('')
const message = ref('')
const work = reactive({})
const ns = reactive({ site_name: '', contract: '', crew: '', area_sqm: 0, frequency: 'Weekly', weekdays: 'Mon,Wed', day_of_month: 1, billing_basis: 'Per site', rate: 0, extra_visit_rate: 0, deep_clean_rate: 0, checklist: '' })
const nc = reactive({ crew_name: '', supervisor: '', members: '' })
const bill = reactive({ site: '', start: '', end: '' })

const crewOptions = computed(() => [{ label: __('Choose a crew'), value: '' }, ...crews.value.map((c) => ({ label: c.crew_name, value: c.name }))])
const siteOptions = computed(() => [{ label: __('Choose a site'), value: '' }, ...sites.value.map((s) => ({ label: s.site_name, value: s.name }))])
const crewName = (n) => crews.value.find((c) => c.name === n)?.crew_name || '-'

async function load() {
  ;[overview.value, sites.value, crews.value, quality.value] = await Promise.all([
    api('cleaning.overview', { day: day.value || undefined }),
    api('cleaning.sites'),
    api('cleaning.crews'),
    api('cleaning.quality'),
  ])
  day.value = overview.value.day
  for (const v of overview.value.today) work[v.name] ||= { hours: 0, item: '', stock: '', quantity: 1, unit_cost: 0, score: '', note: '' }
  loaded.value = true
}
async function run(fn, done) {
  busy.value = true
  error.value = ''
  message.value = ''
  try {
    await fn()
    if (done) message.value = done
    await load()
  } catch (e) {
    error.value = e.messages?.[0] || e.message
  } finally {
    busy.value = false
  }
}
const finish = (v) => {
  const w = work[v.name]
  const uses = w.item ? [{ item_name: w.item, item_code: w.stock || null, quantity: w.quantity, unit_cost: w.unit_cost }] : []
  return run(() => api('cleaning.complete_visit', { visit: v.name, hours: w.hours, uses }), __('Visit finished'))
}
const rate = (v) => run(() => api('cleaning.score_visit', { visit: v.name, score: work[v.name].score, note: work[v.name].note }), __('Score saved'))
const plan = (s) => run(async () => {
  const r = await api('cleaning.plan', { site: s.name, start: day.value, days: 14 })
  message.value = `${r.created} ${__('visits planned')}`
})
const addSite = () => run(() => api('cleaning.save_site', { values: { ...ns, contract: ns.contract || null, crew: ns.crew || null } }), __('Site added'))
const addCrew = () => run(async () => {
  const members = nc.members.split(',').map((m) => m.trim()).filter(Boolean).map((member_name) => ({ member_name }))
  await api('cleaning.save_crew', { values: { crew_name: nc.crew_name, supervisor: nc.supervisor, members } })
  nc.crew_name = ''
  nc.members = ''
}, __('Crew added'))
async function previewBill() {
  error.value = ''
  try {
    preview.value = await api('cleaning.billing_preview', { site: bill.site, start: bill.start, end: bill.end })
    history.value = await api('cleaning.billing_history', { site: bill.site })
  } catch (e) {
    error.value = e.messages?.[0] || e.message
  }
}
const billPeriod = () => run(async () => {
  await api('cleaning.bill_period', { site: bill.site, start: bill.start, end: bill.end })
  await previewBill()
}, __('Period billed'))
onMounted(() => run(async () => {
  const d = new Date()
  const iso = (x) => new Date(x.getTime() - x.getTimezoneOffset() * 60000).toISOString().slice(0, 10)
  bill.start = iso(new Date(d.getFullYear(), d.getMonth() - 1, 1))
  bill.end = iso(new Date(d.getFullYear(), d.getMonth(), 0))
}))
</script>
