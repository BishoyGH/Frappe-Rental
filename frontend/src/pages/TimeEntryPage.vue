<template>
  <PageHeader :title="__('Time entry')" />
  <div class="min-w-0 flex-1 overflow-auto px-4 py-3" data-testid="time-entry">
    <div class="mb-3 flex gap-1 border-b">
      <button
        v-for="t in tabs"
        :key="t.key"
        class="-mb-px border-b-2 px-3 py-1.5"
        :class="tab === t.key ? 'border-ink-gray-9 font-medium' : 'border-transparent text-ink-gray-5'"
        :data-testid="`te-tab-${t.key}`"
        @click="show(t.key)"
      >
        {{ t.label }}<span v-if="t.count" class="ms-1 rounded bg-surface-gray-3 px-1.5 text-sm">{{ t.count }}</span>
      </button>
    </div>
    <div v-if="error" class="mb-3 rounded bg-red-50 p-2.5 text-red-700" data-testid="te-error">{{ error }}</div>
    <div v-if="message" class="mb-3 rounded bg-surface-green-2 p-2.5 text-ink-green-3" data-testid="te-message">{{ message }}</div>

    <div v-if="tab === 'mine'" class="grid max-w-5xl gap-4 lg:grid-cols-2">
      <section class="rounded border p-3" data-testid="te-log">
        <h2 class="mb-2 font-semibold">{{ __('Log hours') }}</h2>
        <FormControl v-model="form.booking" type="select" :label="__('Booking')" :options="bookingOptions" data-testid="te-booking" />
        <div v-if="pools.length" class="mt-1 text-sm text-ink-gray-6" data-testid="te-pool">
          {{ __('Contract hours left') }}: <b>{{ pools.map((p) => p.remaining).join(', ') }}</b>
        </div>
        <div class="mt-2 grid grid-cols-2 gap-2">
          <FormControl v-model="form.day" type="date" :label="__('Date')" data-testid="te-day" />
          <FormControl v-model="form.hours" type="number" step="0.25" :label="__('Hours')" data-testid="te-hours" />
        </div>
        <FormControl v-model="form.note" type="text" class="mt-2" :label="__('Note')" data-testid="te-note" />
        <details class="mt-2" data-testid="te-parts">
          <summary class="cursor-pointer text-ink-gray-6">{{ __('Parts used') }}</summary>
          <div class="mt-1 grid grid-cols-3 gap-2">
            <FormControl v-model="part.item_code" type="text" :placeholder="__('Item')" data-testid="te-part-item" />
            <FormControl v-model="part.qty" type="number" :placeholder="__('Quantity')" data-testid="te-part-qty" />
            <FormControl v-model="part.warehouse" type="text" :placeholder="__('Warehouse')" data-testid="te-part-warehouse" />
          </div>
        </details>
        <details v-if="meterRows.length" class="mt-2" open data-testid="te-meters">
          <summary class="cursor-pointer text-ink-gray-6">{{ __('Meter readings') }}</summary>
          <p class="mt-1 text-sm text-ink-gray-5">{{ __('Read the meters on this visit. Hours are billed from the time entry and extra use from the readings, never both.') }}</p>
          <div v-for="m in meterRows" :key="m.name" class="mt-1 flex items-center gap-2" data-testid="te-meter">
            <span class="flex-1">{{ m.meter_label || m.name }} · {{ m.rental_unit }}<span class="block text-sm text-ink-gray-5">{{ __('Last reading') }}: {{ m.last_reading ?? '-' }} {{ m.meter_unit }}</span></span>
            <FormControl v-model="meterValues[m.name]" type="number" :placeholder="__('Reading')" data-testid="te-meter-reading" />
          </div>
        </details>
        <Button class="mt-3" variant="solid" :label="__('Log time')" :loading="busy" :disabled="!form.booking || !form.hours" data-testid="te-submit" @click="logTime" />
      </section>

      <section class="rounded border p-3" data-testid="te-timer">
        <h2 class="mb-2 font-semibold">{{ __('Timer') }}</h2>
        <template v-if="timer">
          <div class="text-3xl font-semibold tabular-nums" data-testid="te-clock">{{ clock }}</div>
          <div class="text-ink-gray-6">{{ timer.rental_booking }}<span v-if="timer.note"> · {{ timer.note }}</span></div>
          <div class="mt-3 flex gap-2">
            <Button variant="solid" theme="red" :label="__('Stop and log')" :loading="busy" data-testid="te-stop" @click="stopTimer" />
            <Button :label="__('Discard')" data-testid="te-discard" @click="discardTimer" />
          </div>
        </template>
        <template v-else>
          <p class="mb-2 text-ink-gray-6">{{ __('Start a timer on the booking chosen on the left.') }}</p>
          <Button variant="solid" theme="green" :label="__('Start timer')" :disabled="!form.booking || isContract" :loading="busy" data-testid="te-start" @click="startTimer" />
        </template>
      </section>

      <section class="lg:col-span-2" data-testid="te-totals">
        <div class="mb-2 flex gap-6">
          <div><div class="text-sm text-ink-gray-5">{{ __('Today') }}</div><div class="text-xl font-semibold" data-testid="te-day-hours">{{ totals.day_hours }} {{ __('h') }}</div></div>
          <div><div class="text-sm text-ink-gray-5">{{ __('This week') }}</div><div class="text-xl font-semibold" data-testid="te-week-hours">{{ totals.week_hours }} {{ __('h') }}</div></div>
        </div>
        <p v-if="loaded && !totals.entries.length" class="text-ink-gray-5" data-testid="te-empty">{{ __('No hours logged this week.') }}</p>
        <table v-if="totals.entries.length" class="w-full border-collapse">
          <thead><tr><th v-for="h in ['Date', 'Booking', 'Hours', 'Note', 'Status']" :key="h" :class="th">{{ __(h) }}</th></tr></thead>
          <tbody>
            <tr v-for="e in totals.entries" :key="e.timesheet + e.date" data-testid="te-entry">
              <td :class="td">{{ fmtDate(e.date) }}</td>
              <td :class="td"><router-link v-if="e.rental_booking" :to="{ name: 'BookingDetail', params: { name: e.rental_booking } }" class="text-ink-blue-3 hover:underline">{{ e.rental_booking }}</router-link><span v-else>{{ e.rental_contract }}</span></td>
              <td :class="td">{{ e.hours }}</td>
              <td :class="td">{{ e.note || '-' }}</td>
              <td :class="td"><Badge :label="__(e.status)" :theme="statusTheme(e.status)" /></td>
            </tr>
          </tbody>
        </table>
      </section>
    </div>

    <div v-if="tab === 'approvals'" data-testid="te-approvals">
      <p v-if="loaded && !pending.length" class="text-ink-gray-5" data-testid="te-approvals-empty">{{ __('Nothing waits for approval.') }}</p>
      <table v-if="pending.length" class="w-full max-w-5xl border-collapse">
        <thead><tr><th v-for="h in ['Logged by', 'Booking', 'Date', 'Hours', 'Note', '']" :key="h" :class="th">{{ __(h) }}</th></tr></thead>
        <tbody>
          <tr v-for="r in pending" :key="r.name" data-testid="te-pending">
            <td :class="td">{{ r.owner_name }}</td>
            <td :class="td">{{ r.rental_booking || r.rental_contract }}</td>
            <td :class="td">{{ fmtDate(r.start_date) }}</td>
            <td :class="td">{{ r.total_hours }}</td>
            <td :class="td">{{ r.note || '-' }}</td>
            <td :class="td">
              <div class="flex items-center gap-2">
                <FormControl v-model="reasons[r.name]" type="text" :placeholder="__('Reason')" data-testid="te-reason" />
                <Button size="sm" variant="solid" :label="__('Approve')" data-testid="te-approve" @click="decide(r, true)" />
                <Button size="sm" :label="__('Reject')" data-testid="te-reject" @click="decide(r, false)" />
              </div>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <div v-if="tab === 'unbilled'" data-testid="te-unbilled">
      <p v-if="loaded && !unbilled.length" class="text-ink-gray-5" data-testid="te-unbilled-empty">{{ __('Every logged hour has been billed.') }}</p>
      <table v-if="unbilled.length" class="w-full max-w-5xl border-collapse">
        <thead><tr><th v-for="h in ['Timesheet', 'Booking', 'Date', 'Hours', 'Days waiting', '']" :key="h" :class="th">{{ __(h) }}</th></tr></thead>
        <tbody>
          <tr v-for="r in unbilled" :key="r.name" data-testid="te-unbilled-row">
            <td :class="td">{{ r.name }}</td>
            <td :class="td">{{ r.rental_booking || r.rental_contract }}</td>
            <td :class="td">{{ fmtDate(r.start_date) }}</td>
            <td :class="td">{{ r.total_billable_hours }}</td>
            <td :class="td">{{ r.days }}</td>
            <td :class="td"><Button size="sm" :label="__('Bill now')" data-testid="te-bill-now" @click="billNow(r)" /></td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
</template>

<script setup>
import { Badge, Button, FormControl } from 'frappe-ui'
import { computed, onBeforeUnmount, onMounted, reactive, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import PageHeader from '../components/PageHeader.vue'
import { api } from '../lib/api'
import { fmtDate } from '../lib/format'
import { __ } from '../lib/translate'

const th = 'bg-surface-gray-1 px-2.5 py-1.5 text-start text-sm font-medium text-ink-gray-5'
const td = 'border-b px-2.5 py-2 text-ink-gray-7'
const route = useRoute()
const tab = ref(route.query.tab || 'mine')
const bookings = ref([])
const contracts = ref([])
const totals = ref({ day_hours: 0, week_hours: 0, entries: [] })
const pending = ref([])
const unbilled = ref([])
const timer = ref(null)
const now = ref(Date.now())
const isManager = ref(false)
const loaded = ref(false)
const busy = ref(false)
const error = ref('')
const message = ref('')
const reasons = reactive({})
const today = new Date().toLocaleDateString('en-CA')
const form = reactive({ booking: '', day: today, hours: '', note: '' })
const part = reactive({ item_code: '', qty: '', warehouse: '' })
const errText = (e) => e.messages?.[0] || e.message || __('Something went wrong')
const statusTheme = (s) => ({ Submitted: 'green', Approved: 'green', Pending: 'orange', Rejected: 'red' })[s] || 'gray'
let ticker

const tabs = computed(() => [
  { key: 'mine', label: __('My time') },
  ...(isManager.value
    ? [
        { key: 'approvals', label: __('Approvals'), count: pending.value.length },
        { key: 'unbilled', label: __('Unbilled hours'), count: unbilled.value.length },
      ]
    : []),
])
const bookingOptions = computed(() => [
  { label: '', value: '' },
  ...bookings.value.map((b) => ({ label: `${b.name} · ${b.customer_name}`, value: b.name })),
  ...contracts.value.map((c) => ({ label: `${__('Contract')} ${c.name} · ${c.customer_name}`, value: `contract:${c.name}` })),
])
const meterRows = ref([])
const meterValues = reactive({})
watch(
  () => form.booking,
  async (v) => {
    meterRows.value = []
    if (!v) return
    const target = v.startsWith('contract:') ? { contract: v.slice('contract:'.length) } : { booking: v }
    try {
      meterRows.value = await api('timesheets.booking_meters', target)
    } catch {
      meterRows.value = []
    }
  },
)
const isContract = computed(() => form.booking.startsWith('contract:'))
const pools = computed(() => {
  if (isContract.value) return contracts.value.find((c) => `contract:${c.name}` === form.booking)?.balance || []
  return bookings.value.find((b) => b.name === form.booking)?.balance || []
})
const clock = computed(() => {
  const s = Math.max(0, (timer.value?.elapsed_seconds || 0) + Math.floor((now.value - timer.value.loadedAt) / 1000))
  const p = (n) => String(n).padStart(2, '0')
  return `${p(Math.floor(s / 3600))}:${p(Math.floor((s % 3600) / 60))}:${p(s % 60)}`
})

async function guarded(fn) {
  error.value = ''
  message.value = ''
  busy.value = true
  try {
    await fn()
  } catch (e) {
    error.value = errText(e)
  } finally {
    busy.value = false
  }
}
async function loadMine() {
  const [b, t, tm, c] = await Promise.all([api('timesheets.my_bookings'), api('timesheets.my_totals'), api('timesheets.timer_status'), api('timesheets.my_contracts')])
  bookings.value = b
  contracts.value = c
  totals.value = t
  timer.value = tm ? { ...tm, loadedAt: Date.now() } : null
}
async function loadManager() {
  try {
    const [p, u] = await Promise.all([api('timesheets.pending_approvals'), api('timesheets.unbilled_hours')])
    pending.value = p
    unbilled.value = u
    isManager.value = true
  } catch {
    isManager.value = false
  }
}
async function show(key) {
  tab.value = key
  await reload()
}
async function reload() {
  try {
    await Promise.all([loadMine(), loadManager()])
  } catch (e) {
    error.value = errText(e)
  }
  loaded.value = true
}
const logTime = () =>
  guarded(async () => {
    const parts = part.item_code && Number(part.qty) ? [{ item_code: part.item_code, qty: Number(part.qty), warehouse: part.warehouse || undefined }] : undefined
    const readings = meterRows.value
      .filter((m) => meterValues[m.name] !== undefined && meterValues[m.name] !== '')
      .map((m) => ({ meter: m.name, reading: Number(meterValues[m.name]) }))
    const target = isContract.value ? { contract: form.booking.slice('contract:'.length) } : { booking: form.booking }
    const r = await api('timesheets.log_time', { ...target, day: form.day, hours: Number(form.hours), note: form.note || undefined, parts, readings })
    message.value = r.status === 'Submitted' ? __('Logged {0} h.').replace('{0}', r.hours) : __('Logged {0} h. It waits for approval.').replace('{0}', r.hours)
    form.hours = ''
    form.note = ''
    Object.assign(part, { item_code: '', qty: '', warehouse: '' })
    for (const k of Object.keys(meterValues)) delete meterValues[k]
    await reload()
  })
const startTimer = () =>
  guarded(async () => {
    await api('timesheets.timer_start', { booking: form.booking, note: form.note || undefined })
    await reload()
  })
const stopTimer = () =>
  guarded(async () => {
    const r = await api('timesheets.timer_stop')
    message.value = __('Logged {0} h.').replace('{0}', r.hours)
    await reload()
  })
const discardTimer = () =>
  guarded(async () => {
    await api('timesheets.timer_discard')
    await reload()
  })
const decide = (r, approve) =>
  guarded(async () => {
    await api(approve ? 'timesheets.approve_timesheet' : 'timesheets.reject_timesheet', approve ? { name: r.name } : { name: r.name, reason: reasons[r.name] || undefined })
    await reload()
  })
const billNow = (r) =>
  guarded(async () => {
    await api('timesheets.bill_unbilled', { name: r.name })
    await reload()
  })

onMounted(() => {
  reload()
  ticker = setInterval(() => (now.value = Date.now()), 1000)
})
onBeforeUnmount(() => clearInterval(ticker))
</script>
