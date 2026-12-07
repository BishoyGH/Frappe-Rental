<template>
  <PageHeader :title="__('Meters')" icon="⏱️" :hint="__('Meters count how much a unit is used: hours run, km, pages, kWh. Add a meter to a unit, then take readings at hand-over or here. Usage above the contract allowance is billed as extra.')" />
  <div class="min-w-0 flex-1 overflow-auto px-4 py-3" data-testid="meters">
    <div class="mb-3 flex gap-2" role="tablist">
      <Button v-for="t in tabs" :key="t.id" :label="t.label" :variant="tab === t.id ? 'solid' : 'subtle'" :data-testid="'mt-tab-' + t.id" @click="tab = t.id" />
    </div>
    <div v-if="error" class="mb-3 rounded bg-red-50 p-2.5 text-red-700" data-testid="mt-error">{{ error }}</div>
    <div v-if="message" class="mb-3 rounded bg-green-50 p-2.5 text-green-800" data-testid="mt-message">{{ message }}</div>

    <section v-if="tab === 'usage'" data-testid="mt-usage">
      <p v-if="loaded && !usage.contracts.length" class="text-ink-gray-5" data-testid="mt-usage-empty">{{ __('No contract counts its allowance over a period yet. Set an allowance period on a contract to see its use here.') }}</p>
      <table v-if="usage.contracts.length" class="w-full max-w-4xl border-collapse">
        <thead><tr><th v-for="h in ['Contract', 'Period', 'Used', 'Allowance', 'Extra', 'To bill']" :key="h" :class="th">{{ __(h) }}</th></tr></thead>
        <tbody>
          <tr v-for="r in usage.contracts" :key="r.contract" :class="r.near_limit ? 'bg-red-50' : ''" data-testid="mt-usage-row">
            <td :class="td"><router-link :to="{ name: 'ContractDetail', params: { name: r.contract } }" class="text-ink-blue-3 hover:underline">{{ r.contract }}</router-link></td>
            <td :class="td">{{ fmtDate(r.start) }} → {{ fmtDate(r.end) }}</td>
            <td :class="td">
              <div class="flex items-center gap-2">
                <div class="h-2 w-24 overflow-hidden rounded bg-surface-gray-2"><div class="h-2" :class="r.near_limit ? 'bg-red-500' : 'bg-green-600'" :style="{ width: Math.min(r.percent, 100) + '%' }" /></div>
                {{ r.used }} {{ r.meter_unit }} ({{ r.percent }}%)
              </div>
            </td>
            <td :class="td">{{ r.allowance }}</td>
            <td :class="td">{{ r.extra }}</td>
            <td :class="td">{{ r.amount ? fmtMoney(r.amount, r.currency) : '-' }}</td>
          </tr>
        </tbody>
      </table>
      <h2 v-if="usage.overdue.length" class="mb-1 mt-4 font-semibold">{{ __('Readings overdue') }}</h2>
      <div v-for="o in usage.overdue" :key="o.meter" class="border-b py-1.5" data-testid="mt-overdue">{{ o.contract }} · {{ o.unit }} · {{ __('last reading') }} {{ fmtDate(o.last) }} ({{ o.days }} {{ __('days ago') }})</div>
    </section>

    <section v-if="tab === 'meters'" data-testid="mt-meters">
      <div class="mb-4 flex flex-wrap items-end gap-2 rounded border p-3" data-testid="mt-new">
        <FormControl v-model="nm.unit" :label="__('Unit')" placeholder="RU-00001" data-testid="mt-new-unit" />
        <FormControl v-model="nm.kind" type="select" :label="__('Kind')" :options="kinds" data-testid="mt-new-kind" />
        <FormControl v-model="nm.meter_unit" :label="__('Unit of measure')" placeholder="km" data-testid="mt-new-uom" />
        <FormControl v-model="nm.start_value" type="number" :label="__('Start value')" />
        <FormControl v-model="nm.rollover_limit" type="number" :label="__('Rollover limit')" />
        <FormControl v-model="nm.max_jump" type="number" :label="__('Largest believable jump')" />
        <Button :label="__('Add meter')" variant="solid" :loading="busy" data-testid="mt-new-save" @click="addMeter" />
      </div>
      <p v-if="loaded && !meters.length" class="text-ink-gray-5" data-testid="mt-empty">{{ __('No meters yet.') }}</p>
      <table v-if="meters.length" class="w-full max-w-5xl border-collapse">
        <thead><tr><th v-for="h in ['Meter', 'Unit', 'Last reading', 'Status', '']" :key="h" :class="th">{{ __(h) }}</th></tr></thead>
        <tbody>
          <template v-for="m in meters" :key="m.name">
            <tr data-testid="mt-row">
              <td :class="td">{{ m.meter_label || m.name }}<span class="ms-1 text-ink-gray-5">{{ m.kind }}</span></td>
              <td :class="td">{{ m.rental_unit }}</td>
              <td :class="td">{{ m.last_reading ?? '-' }} {{ m.meter_unit }}<span v-if="m.estimated" class="ms-1 text-ink-gray-5">({{ __('estimated') }})</span><span v-if="m.last_on" class="block text-sm text-ink-gray-5">{{ fmtDate(m.last_on, true) }}</span></td>
              <td :class="td"><Badge :label="__(m.status)" :theme="m.status === 'Active' ? 'green' : 'gray'" /></td>
              <td :class="td"><Button :label="open === m.name ? __('Close') : __('Open')" size="sm" data-testid="mt-open" @click="toggle(m)" /></td>
            </tr>
            <tr v-if="open === m.name" data-testid="mt-detail">
              <td colspan="5" class="border-b bg-surface-gray-1 px-2.5 py-3">
                <div v-if="m.status === 'Active'" class="mb-3 flex flex-wrap items-end gap-2">
                  <FormControl v-model="act.booking" :label="__('Booking')" :placeholder="m.booking || 'RB-2026-00001'" data-testid="mt-booking" />
                  <FormControl v-model="act.reading" type="number" :label="__('Reading')" data-testid="mt-reading" />
                  <FormControl v-model="act.estimated" type="checkbox" :label="__('Estimated')" />
                  <Button :label="__('Add reading')" variant="solid" :loading="busy" data-testid="mt-add-reading" @click="addReading(m)" />
                  <Button :label="__('Estimate')" :loading="busy" @click="estimate(m)" />
                  <FormControl v-model="act.value" type="number" :label="__('New value after swap or reset')" />
                  <Button :label="__('Reset')" :loading="busy" data-testid="mt-reset" @click="reset(m)" />
                  <Button :label="__('Replace meter')" :loading="busy" data-testid="mt-swap" @click="swap(m)" />
                </div>
                <p v-if="m.replaced_by" class="mb-2 text-sm">{{ __('Replaced by') }} {{ m.replaced_by }}</p>
                <table class="w-full border-collapse text-sm">
                  <tbody>
                    <tr v-for="h in history" :key="h.name" data-testid="mt-history-row">
                      <td :class="td">{{ fmtDate(h.read_on, true) }}</td><td :class="td">{{ h.reading }}</td>
                      <td :class="td">
                        <Badge v-if="h.estimated" :label="__('Estimated')" theme="orange" />
                        <Badge v-if="h.is_reset" :label="__('Reset')" theme="blue" />
                        <Badge v-if="h.rolled_over" :label="__('Rollover')" theme="blue" />
                        <Badge v-if="h.rental_timesheet" :label="__('With time entry')" theme="gray" />
                        <Badge v-if="h.review_status" :label="__(h.review_status)" :theme="h.review_status === 'Approved' ? 'green' : h.review_status === 'Pending' ? 'orange' : 'red'" />
                      </td>
                      <td :class="td">{{ h.rental_booking }}</td>
                    </tr>
                  </tbody>
                </table>
              </td>
            </tr>
          </template>
        </tbody>
      </table>
    </section>

    <section v-if="tab === 'review'" data-testid="mt-review">
      <p class="mb-2 text-ink-gray-5">{{ __('These readings went down, or jumped more than expected. They do not count until a manager accepts them.') }}</p>
      <p v-if="loaded && !queue.length" class="text-ink-gray-5" data-testid="mt-review-empty">{{ __('Nothing waits for review.') }}</p>
      <div v-for="r in queue" :key="r.name" class="flex flex-wrap items-center gap-3 border-b py-2" data-testid="mt-review-row">
        <span class="flex-1">{{ r.rental_unit }} · <b>{{ r.reading }}</b> {{ r.meter_unit }} · {{ fmtDate(r.read_on, true) }}<span class="block text-sm text-red-700">{{ r.review_reason }}</span><a v-if="r.photo" :href="r.photo" target="_blank" rel="noopener" class="text-sm text-ink-blue-3 hover:underline" data-testid="mt-photo">{{ __('Photo of the meter') }}</a></span>
        <Button :label="__('Accept')" variant="solid" data-testid="mt-accept" @click="decide(r, 1)" />
        <Button :label="__('Reject')" data-testid="mt-reject" @click="decide(r, 0)" />
      </div>
    </section>
  </div>
</template>

<script setup>
import { Badge, Button, FormControl } from 'frappe-ui'
import { onMounted, reactive, ref } from 'vue'
import PageHeader from '../components/PageHeader.vue'
import { api } from '../lib/api'
import { fmtDate, fmtMoney } from '../lib/format'
import { __ } from '../lib/translate'

const th = 'bg-surface-gray-1 px-2.5 py-1.5 text-start text-sm font-medium text-ink-gray-5'
const td = 'border-b px-2.5 py-2 text-ink-gray-7'
const tabs = [
  { id: 'usage', label: __('Usage') },
  { id: 'meters', label: __('Meters') },
  { id: 'review', label: __('To review') },
]
const kinds = ['Hours', 'Distance', 'Pages', 'Energy', 'Water', 'Count', 'Other'].map((k) => ({ label: __(k), value: k }))
const tab = ref('usage')
const usage = ref({ contracts: [], overdue: [] })
const meters = ref([])
const queue = ref([])
const history = ref([])
const open = ref('')
const loaded = ref(false)
const busy = ref(false)
const error = ref('')
const message = ref('')
const nm = reactive({ unit: '', kind: 'Hours', meter_unit: '', start_value: 0, rollover_limit: 0, max_jump: 0 })
const act = reactive({ booking: '', reading: '', value: 0, estimated: false })

async function load() {
  ;[usage.value, meters.value, queue.value] = await Promise.all([api('metering.usage_overview'), api('metering.meters'), api('metering.review_queue')])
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
    if (open.value) history.value = await api('metering.history', { meter: open.value })
  } catch (e) {
    error.value = e.messages?.[0] || e.message
  } finally {
    busy.value = false
  }
}
async function toggle(m) {
  open.value = open.value === m.name ? '' : m.name
  act.booking = m.booking || ''
  history.value = open.value ? await api('metering.history', { meter: m.name }) : []
}
const addMeter = () =>
  run(async () => {
    await api('metering.create_meter', { ...nm, label: null })
    nm.unit = ''
  }, __('Meter added'))
const addReading = (m) =>
  run(async () => {
    const r = await api('metering.add_reading', { booking: act.booking, unit: m.rental_unit, reading: act.reading, meter: m.name, estimated: act.estimated ? 1 : 0 })
    message.value = r.review_status === 'Pending' ? __('Saved. It waits in "To review" before it counts.') : __('Reading saved')
  })
const estimate = (m) => run(() => api('metering.estimate', { meter: m.name, booking: act.booking }), __('Estimated reading added'))
const reset = (m) => run(() => api('metering.reset', { meter: m.name, booking: act.booking, final_reading: act.reading, new_value: act.value }), __('Meter reset. Earlier use is kept.'))
const swap = (m) => run(() => api('metering.swap', { meter: m.name, new_start_value: act.value, ...(act.reading !== '' && act.booking ? { final_reading: act.reading, booking: act.booking } : {}) }), __('Meter replaced. History is kept.'))
const decide = (r, approve) => run(() => api('metering.review', { reading: r.name, approve }), approve ? __('Reading accepted') : __('Reading rejected'))
onMounted(() => run(async () => {}))
</script>
