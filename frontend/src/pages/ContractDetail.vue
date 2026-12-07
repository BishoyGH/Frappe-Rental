<template>
  <PageHeader :title="name" :parent="{ label: __('Contracts'), to: { name: 'Contracts' } }">
    <template #title-extra><StatusBadge v-if="c" :status="c.status" /></template>
    <Button v-if="c" :label="__('Print')" data-testid="ct-print" @click="print" />
    <Button v-if="c?.actions.send_for_signature" variant="solid" :label="__('Send for signature')" :loading="busy" data-testid="ct-send" @click="act('contract.request_signature')" />
    <Button v-if="c?.actions.countersign" variant="solid" :label="__('Countersign')" :loading="busy" data-testid="ct-countersign" @click="act('contract.countersign')" />
  </PageHeader>

  <nav class="flex gap-4 border-b px-4" data-testid="tabs">
    <button
      v-for="t in tabs"
      :key="t"
      class="py-2"
      :class="tab === t ? 'font-medium text-ink-gray-9 shadow-[inset_0_-2px_0_theme(colors.gray.900)]' : 'text-ink-gray-5'"
      :data-testid="`tab-${t}`"
      @click="tab = t"
    >{{ __(t) }}</button>
  </nav>

  <div class="min-w-0 flex-1 overflow-auto px-4 py-3">
    <div v-if="error" class="mb-3 rounded bg-red-50 p-2.5 text-red-700" data-testid="ct-error">{{ error }}</div>
    <template v-if="c">
      <div v-if="tab === 'Overview'" class="grid max-w-3xl grid-cols-2 gap-x-8 gap-y-1" data-testid="ct-overview">
        <template v-for="[label, value] in overview" :key="label">
          <span class="text-ink-gray-5">{{ __(label) }}</span><span>{{ value }}</span>
        </template>
      </div>

      <div v-else-if="tab === 'Renewal'" class="max-w-3xl" data-testid="ct-renewal">
        <p class="mb-3 text-ink-gray-6">{{ __('Preview the next term and set the new prices for each machine before you renew. Rent follows the indexation; allowance and over-use rates stay as they are unless you change them.') }}</p>
        <div class="mb-3 flex flex-wrap items-end gap-2">
          <FormControl v-model="ren.term" type="number" :label="__('Term (months)')" data-testid="ren-term" />
          <FormControl v-model="ren.pct" type="number" :label="__('Indexation (%)')" data-testid="ren-pct" />
          <Button :label="__('Preview')" :loading="busy" data-testid="ren-preview" @click="previewRenewal" />
        </div>
        <table v-if="renView" class="mb-3 w-full border-collapse" data-testid="ren-table">
          <thead><tr><th v-for="h in ['Change', 'Current', 'Proposed']" :key="h" :class="th">{{ __(h) }}</th></tr></thead>
          <tbody>
            <tr v-for="(r, i) in renView.changes" :key="i" data-testid="ren-row">
              <td :class="td">{{ r.label }}</td>
              <td :class="td">{{ r.current }}</td>
              <td :class="td">
                <input v-if="r.row" v-model.number="renEdits[r.row + '|' + r.field]" type="number" min="0" step="any" class="w-28 rounded border-gray-300 py-1 text-sm" :aria-label="r.label" data-testid="ren-input" />
                <span v-else>{{ r.proposed }}</span>
              </td>
            </tr>
          </tbody>
        </table>
        <p v-if="renView?.already_renewed" class="mb-2 text-ink-gray-6" data-testid="ren-done">{{ __('Already renewed as {0}.', [renView.already_renewed]) }}</p>
        <Button v-if="renView && !renView.already_renewed" variant="solid" :label="__('Renew with these prices')" :loading="busy" data-testid="ren-go" @click="renewNow" />
      </div>

      <div v-else-if="tab === 'Terms'" data-testid="ct-terms">
        <p v-if="c.terms.template" class="mb-2 text-sm text-ink-gray-5">{{ c.terms.template }} · v{{ c.terms.version || 1 }}</p>
        <div v-if="c.terms.html" class="prose max-w-3xl" v-html="c.terms.html" />
        <p v-else class="text-ink-gray-5">{{ __('Terms are written when the contract is sent for signature.') }}</p>
        <h3 v-if="c.amendments.length" class="mb-1 mt-4 font-semibold">{{ __('Amendments') }}</h3>
        <div v-for="a in c.amendments" :key="a.effective_date + a.reason" class="text-ink-gray-7">{{ fmtDate(a.effective_date) }} · {{ a.reason }}</div>
      </div>

      <table v-else-if="tab === 'Allocations'" class="w-full min-w-[640px] border-collapse" data-testid="ct-allocations">
        <thead><tr><th v-for="h in ['Type', 'Item / unit', 'Print type', 'From', 'To', 'Qty / capacity', 'Rent', 'Allowance', 'Over-use rate', 'Status']" :key="h" :class="th">{{ __(h) }}</th></tr></thead>
        <tbody>
          <tr v-for="a in c.allocations" :key="a.name">
            <td :class="td">{{ a.allocation_type }}</td>
            <td :class="td">{{ a.rental_unit || a.rental_item }}</td>
            <td :class="td">{{ a.print_type ? __(a.print_type) : '–' }}</td>
            <td :class="td">{{ fmtDate(a.from_date) }}</td>
            <td :class="td">{{ fmtDate(a.to_date) }}</td>
            <td :class="td">{{ a.capacity ? `${a.capacity_used || 0} / ${a.capacity}` : a.qty }}</td>
            <td :class="td" data-testid="ct-alloc-rent">{{ a.rate_override || '–' }}</td>
            <td :class="td" data-testid="ct-alloc-allowance">{{ a.included_allowance || '–' }}</td>
            <td :class="td" data-testid="ct-alloc-rate">{{ a.overage_rate || '–' }}</td>
            <td :class="td">{{ a.status }}</td>
          </tr>
          <tr v-if="!c.allocations.length"><td colspan="10" :class="td + ' text-ink-gray-5'">{{ __('Nothing allocated.') }}</td></tr>
        </tbody>
      </table>

      <div v-else-if="tab === 'Billing'" data-testid="ct-billing">
        <div v-if="c.billing.plan" class="mb-4 max-w-3xl">
          <h3 class="mb-1 font-semibold">{{ __('Billing plan') }}</h3>
          <div>{{ c.billing.plan.frequency }} · {{ c.billing.plan.timing }} · {{ c.billing.plan.alignment }}</div>
        </div>
        <p v-else class="mb-4 text-ink-gray-5">{{ __('No billing plan on this contract.') }}</p>
      </div>

      <div v-else-if="tab === 'Milestones'" data-testid="ct-milestones">
        <table class="mb-6 w-full max-w-3xl border-collapse">
          <thead><tr><th v-for="h in ['Due', 'Milestone', 'Remind days before', 'Status']" :key="h" :class="th">{{ __(h) }}</th></tr></thead>
          <tbody>
            <tr v-for="m in c.milestones" :key="m.title + m.due_date" data-testid="ct-milestone">
              <td :class="td">{{ fmtDate(m.due_date) }}</td>
              <td :class="td">{{ m.title }}</td>
              <td :class="td">{{ m.reminder_days }}</td>
              <td :class="td"><Badge :label="m.done ? __('Done') : __('Open')" :theme="m.done ? 'green' : 'gray'" /></td>
            </tr>
            <tr v-if="!c.milestones.length"><td colspan="4" :class="td + ' text-ink-gray-5'">{{ __('No milestones.') }}</td></tr>
          </tbody>
        </table>
        <h3 class="mb-1 font-semibold">{{ __('Price overrides') }}</h3>
        <table class="w-full max-w-3xl border-collapse" data-testid="ct-overrides">
          <thead><tr><th v-for="h in ['Item', 'Time unit', 'Contract rate']" :key="h" :class="th">{{ __(h) }}</th></tr></thead>
          <tbody>
            <tr v-for="o in c.price_overrides" :key="o.rental_item + o.time_unit">
              <td :class="td">{{ o.rental_item }}</td>
              <td :class="td">{{ o.time_unit || __('Any') }}</td>
              <td :class="td">{{ Number(o.rate).toFixed(2) }} {{ c.currency || '' }}</td>
            </tr>
            <tr v-if="!c.price_overrides.length"><td colspan="3" :class="td + ' text-ink-gray-5'">{{ __('The rate card applies.') }}</td></tr>
          </tbody>
        </table>
      </div>

      <div v-else-if="tab === 'Service levels'" class="max-w-3xl" data-testid="ct-sla">
        <p v-if="!c.sla_response_hours" class="text-ink-gray-5" data-testid="sla-none">{{ __('This contract has no service levels.') }}</p>
        <div v-if="sla" class="grid grid-cols-2 gap-x-8 gap-y-1">
          <template v-for="[label, value] in slaRows" :key="label"><span class="text-ink-gray-5">{{ __(label) }}</span><span data-testid="sla-row">{{ value }}</span></template>
        </div>
        <Button v-if="sla && sla.breached > sla.credited" class="mt-3" variant="solid" :label="__('Credit missed visits')" :loading="busy" data-testid="sla-credit" @click="creditSla" />
        <div v-if="slaMsg" class="mt-3 rounded bg-green-50 p-2.5 text-green-700" data-testid="sla-msg">{{ slaMsg }}</div>
      </div>

      <div v-else-if="tab === 'Sites'" class="max-w-3xl" data-testid="ct-sites">
        <p v-if="!sites.length" class="text-ink-gray-5" data-testid="sites-empty">{{ __('No sites: allocations have no site set.') }}</p>
        <div v-for="s in sites" :key="s.site" class="mb-4" data-testid="site-block">
          <h3 class="mb-1 font-semibold">{{ s.site }}</h3>
          <div class="text-sm text-ink-gray-5">{{ __('Allocations') }}: {{ (s.allocations || []).length }} · {{ __('Visits') }}: {{ (s.visits || []).length }}</div>
          <div v-for="v in s.visits || []" :key="v.name" class="border-b py-1 text-ink-gray-7">{{ fmtDate(v.planned_date) }} · {{ v.visit_type }} · {{ v.status }}</div>
        </div>
      </div>

      <div v-else-if="tab === 'Escalation'" class="max-w-3xl" data-testid="ct-escalation">
        <div class="mb-3 flex flex-wrap items-end gap-2">
          <FormControl v-model="esc.percent" type="number" :label="__('Increase (%)')" data-testid="esc-percent" />
          <FormControl v-model="esc.date" type="date" :label="__('Effective date')" data-testid="esc-date" />
          <Button :label="__('Preview')" data-testid="esc-preview" @click="previewEsc" />
        </div>
        <div v-if="escPreview" class="mb-3 rounded border p-3" data-testid="esc-result">
          <div v-for="r in escPreview.changes" :key="r.label" class="flex justify-between border-b py-1" data-testid="esc-change"><span>{{ r.label }}</span><span>{{ r.current }} → {{ r.proposed }}</span></div>
          <div v-if="escPreview.letter" class="prose mt-2 max-w-none" data-testid="esc-letter" v-html="escPreview.letter" />
          <Button class="mt-3" variant="solid" :label="__('Apply increase')" :loading="busy" data-testid="esc-apply" @click="applyEsc" />
        </div>
        <div v-if="escMsg" class="rounded bg-green-50 p-2.5 text-green-700" data-testid="esc-msg">{{ escMsg }}</div>
      </div>

      <div v-else data-testid="ct-visits">
        <table class="w-full min-w-[640px] border-collapse">
          <thead><tr><th v-for="h in ['Planned', 'Type', 'Status', 'Technician', 'Response due', 'SLA']" :key="h" :class="th">{{ __(h) }}</th></tr></thead>
          <tbody>
            <tr v-for="v in c.visits" :key="v.name">
              <td :class="td">{{ fmtDate(v.planned_date) }}</td>
              <td :class="td">{{ v.visit_type }}</td>
              <td :class="td"><StatusBadge :status="v.status" /></td>
              <td :class="td">{{ v.technician || '–' }}</td>
              <td :class="td">{{ v.response_due ? fmtDate(v.response_due, true) : '–' }}</td>
              <td :class="td"><Badge v-if="v.sla_breached" :label="__('Breached')" theme="red" /></td>
            </tr>
            <tr v-if="!c.visits.length"><td colspan="6" :class="td + ' text-ink-gray-5'">{{ __('No visits.') }}</td></tr>
          </tbody>
        </table>
      </div>

      <template v-if="tab === 'Billing' || tab === 'Bookings and visits'">
        <h3 v-if="tab === 'Billing'" class="mb-1 font-semibold">{{ __('Bookings under this contract') }}</h3>
        <h3 v-else class="mb-1 mt-6 font-semibold">{{ __('Bookings') }}</h3>
        <router-link v-for="b in c.billing.bookings" :key="b.name" :to="{ name: 'BookingDetail', params: { name: b.name } }" class="flex max-w-3xl justify-between border-b py-1.5 hover:bg-surface-gray-1" data-testid="ct-booking">
          <span class="text-ink-blue-3">{{ b.name }}</span>
          <span class="text-ink-gray-6">{{ fmtDate(b.from_datetime, true) }} → {{ fmtDate(b.to_datetime, true) }}</span>
          <span>{{ Number(b.grand_total).toFixed(2) }} {{ b.currency }} · <StatusBadge :status="b.status" /></span>
        </router-link>
        <p v-if="!c.billing.bookings.length" class="text-ink-gray-5">{{ __('No bookings yet.') }}</p>
      </template>
    </template>
  </div>
</template>

<script setup>
import { Badge, Button, FormControl } from 'frappe-ui'
import { computed, onMounted, ref } from 'vue'
import PageHeader from '../components/PageHeader.vue'
import StatusBadge from '../components/StatusBadge.vue'
import { api } from '../lib/api'
import { printDoc } from '../lib/print'
import { fmtDate } from '../lib/format'
import { __ } from '../lib/translate'

const props = defineProps({ name: { type: String, required: true } })
const TABS = ['Overview', 'Terms', 'Allocations', 'Billing', 'Milestones', 'Service levels', 'Sites', 'Escalation', 'Bookings and visits']
const th = 'bg-surface-gray-1 px-2.5 py-1.5 text-start text-sm font-medium text-ink-gray-5'
const td = 'border-b px-2.5 py-2 text-ink-gray-7'
const tabs = computed(() => (c.value?.actions?.renew ? [...TABS, 'Renewal'] : TABS))
const tab = ref('Overview')
const c = ref(null)
const busy = ref(false)
const error = ref('')

const yn = (v) => (v ? __('Yes') : __('No'))
const overview = computed(() => {
  const x = c.value
  if (!x) return []
  return [
    ['Customer', x.customer_name],
    ['Type', x.rental_type || '–'],
    ['Term', `${fmtDate(x.start_date)} → ${x.open_ended ? __('open-ended') : fmtDate(x.end_date)}`],
    ['Auto-renew', x.auto_renew ? `${yn(1)} (${x.renewal_term_months || '–'} ${__('months')})` : yn(0)],
    ['Notice period', x.notice_period_days ? `${x.notice_period_days} ${__('days')}` : '–'],
    ['Early termination fee', x.early_termination_fee ? `${x.early_termination_fee} ${x.currency || ''}` : '–'],
    ['Indexation', x.indexation_percent ? `${x.indexation_percent}% / ${x.price_lock_months || 12} ${__('months')}` : '–'],
    ['Included allowance', x.included_allowance ? `${x.included_allowance} ${x.allowance_unit || ''}` : '–'],
    ['Over-use rate', x.overage_rate ? `${x.overage_rate} ${x.currency || ''}` : '–'],
    ['Invoice layout', x.invoice_layout && x.invoice_layout !== 'Standard' ? __(x.invoice_layout) : __('Standard')],
    ['Rent Item', x.rent_item || '–'],
    ['Over-use Item', x.overage_item || '–'],
    ['Service levels', x.sla_response_hours ? `${x.sla_response_hours} h / ${x.sla_resolution_hours || '–'} h` : '–'],
    ['Visits', x.visit_frequency || '–'],
    ['Signed', x.signed_on ? `${x.signed_by}, ${fmtDate(x.signed_on, true)}` : '–'],
    ['Countersigned', x.countersigned_on ? `${x.countersigned_by}, ${fmtDate(x.countersigned_on, true)}` : '–'],
  ]
})

const sla = ref(null)
const sites = ref([])
const slaMsg = ref('')
const esc = ref({ percent: 3, date: '' })
const escPreview = ref(null)
const escMsg = ref('')
const slaRows = computed(() => (sla.value ? [
  ['Requests', sla.value.requests], ['Completed', sla.value.completed], ['Breached', sla.value.breached],
  ['Met', `${sla.value.met_percent}%`], ['Credit per breach', sla.value.credit_per_breach], ['Already credited', sla.value.credited],
] : []))
async function loadExtras() {
  try {
    sla.value = await api('contract_ops.sla_report', { name: props.name })
    sites.value = await api('contract_ops.site_schedule', { name: props.name })
  } catch (e) {
    error.value = errText(e)
  }
}
async function creditSla() {
  busy.value = true
  try {
    const r = await api('contract_ops.apply_sla_credits', { name: props.name })
    slaMsg.value = __('{0} visits credited, {1} in total', [r.credited, r.amount])
    await loadExtras()
  } catch (e) {
    error.value = errText(e)
  } finally {
    busy.value = false
  }
}
async function previewEsc() {
  error.value = ''
  escMsg.value = ''
  try {
    escPreview.value = await api('contract_ops.escalation_preview', { name: props.name, percent: esc.value.percent, effective_date: esc.value.date })
  } catch (e) {
    error.value = errText(e)
  }
}
async function applyEsc() {
  busy.value = true
  try {
    const r = await api('contract_ops.escalate_rent', { name: props.name, percent: esc.value.percent, effective_date: esc.value.date })
    escMsg.value = r.applied === false ? __('This increase was already applied.') : __('Increase applied.')
    escPreview.value = null
    await load()
  } catch (e) {
    error.value = errText(e)
  } finally {
    busy.value = false
  }
}
const ren = ref({ term: null, pct: null })
const renView = ref(null)
const renEdits = ref({})
function renPrices() {
  const out = {}
  for (const [key, value] of Object.entries(renEdits.value)) {
    if (value === '' || value === null) continue
    const [row, field] = key.split('|')
    ;(out[row] ||= {})[field] = value
  }
  return JSON.stringify(out)
}
async function previewRenewal() {
  busy.value = true
  error.value = ''
  try {
    renView.value = await api('contract.renewal_preview', { name: props.name, term_months: ren.value.term || null, indexation_percent: ren.value.pct === null || ren.value.pct === '' ? null : ren.value.pct, prices: renPrices() })
    const next = {}
    for (const r of renView.value.changes) if (r.row) next[r.row + '|' + r.field] = r.proposed
    renEdits.value = next
  } catch (e) {
    error.value = errText(e)
  } finally {
    busy.value = false
  }
}
async function renewNow() {
  busy.value = true
  error.value = ''
  try {
    const r = await api('contract.renew_now', { name: props.name, term_months: ren.value.term || null, indexation_percent: ren.value.pct === null || ren.value.pct === '' ? null : ren.value.pct, prices: renPrices() })
    renView.value = { ...renView.value, already_renewed: r.renewal }
    await load()
  } catch (e) {
    error.value = errText(e)
  } finally {
    busy.value = false
  }
}
async function print() {
  try {
    await printDoc('Rental Contract', props.name)
  } catch (e) {
    error.value = errText(e)
  }
}
const errText = (e) => e.messages?.[0] || e.message || __('Something went wrong')
async function load() {
  try {
    c.value = await api('contract.detail', { name: props.name })
  } catch (e) {
    error.value = errText(e)
  }
}
async function act(method) {
  busy.value = true
  error.value = ''
  try {
    await api(method, { name: props.name })
    await load()
  } catch (e) {
    error.value = errText(e)
  } finally {
    busy.value = false
  }
}
onMounted(() => { load(); loadExtras() })
</script>
