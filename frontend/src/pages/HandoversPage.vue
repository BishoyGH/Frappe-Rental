<template>
  <PageHeader :title="__('Handovers')" icon="📦" :hint="__('Hand items out and take them back. Scan a barcode, tap an NFC tag or type a booking number. Works offline: changes are sent when you are back online.')" />

  <form class="flex flex-wrap items-end gap-2 border-b px-4 py-2" @submit.prevent="lookup">
    <FormControl
      ref="scanBox"
      v-model="code"
      type="text"
      :label="__('Scan a booking, barcode or serial')"
      class="w-80"
      autofocus
      data-testid="ho-scan"
    />
    <ScanButton @scan="onScan" />
    <NfcButton @scan="onScan" />
    <Button type="submit" variant="solid" :label="booking ? __('Add') : __('Find')" :loading="loading" data-testid="ho-find" />
    <Button v-if="booking" :label="__('Clear')" @click="reset" />
  </form>

  <div class="min-w-0 flex-1 overflow-auto px-4 py-3">
    <div v-if="error" class="mb-3 rounded bg-red-50 p-2.5 text-red-700" data-testid="ho-error">{{ error }}</div>
    <div v-if="message" class="mb-3 rounded bg-green-50 p-2.5 text-green-800" data-testid="ho-message">{{ message }}</div>
    <div v-if="stale" class="mb-3 rounded bg-amber-50 p-2.5 text-amber-900" data-testid="ho-stale">
      {{ __('You are offline. Showing the last copy saved on this device. Hand-overs you save now are sent when you are back online.') }}
    </div>

    <template v-if="booking">
      <div class="mb-3 flex flex-wrap items-center gap-3">
        <router-link :to="{ name: 'BookingDetail', params: { name: booking.name } }" class="text-lg font-semibold text-ink-gray-9 hover:underline" data-testid="ho-booking">
          {{ booking.name }}
        </router-link>
        <StatusBadge :status="booking.status" />
        <span class="text-ink-gray-6">{{ booking.customer_name }}</span>
        <span class="text-ink-gray-5">{{ fmtDate(booking.from_datetime, true) }} → {{ fmtDate(booking.to_datetime, true) }}</span>
      </div>

      <p v-if="!booking.next_step" class="text-ink-gray-5" data-testid="ho-done">{{ __('Nothing to hand over for this booking.') }}</p>
      <template v-else>
        <h3 class="mb-2 font-semibold" data-testid="ho-step">{{ booking.next_step === 'Return' ? __('Return') : __('Check-out') }}</h3>
        <table class="w-full min-w-[640px] border-collapse" data-testid="ho-lines">
          <thead>
            <tr>
              <th :class="th">{{ __('Scanned') }}</th>
              <th :class="th">{{ __('Unit') }}</th>
              <th :class="th">{{ __('Serial / barcode') }}</th>
              <th v-if="isReturn" :class="th">{{ __('Condition') }}</th>
              <th :class="th">{{ __('Fuel / charge %') }}<Tip :text="__('Enter the fuel or battery level in percent when the item goes out or comes back.')" /></th>
              <th v-if="isReturn" :class="th">{{ __('Notes') }}</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="l in eligible" :key="l.rental_unit" data-testid="ho-line">
              <td :class="td"><input v-model="l.picked" type="checkbox" :aria-label="__('Scanned')" :data-testid="`ho-pick-${l.rental_unit}`" /></td>
              <td :class="td">{{ l.unit_name }}</td>
              <td :class="td">{{ l.serial_no || l.barcode || '-' }}</td>
              <td v-if="isReturn" :class="td">
                <select v-model="l.condition" :aria-label="__('Condition')" class="rounded border-gray-300 py-1 text-base" :data-testid="`ho-cond-${l.rental_unit}`">
                  <option v-for="c in CONDITIONS" :key="c" :value="c">{{ __(c) }}</option>
                </select>
              </td>
              <td :class="td"><input v-model="l.fuel_level" type="number" min="0" max="100" :aria-label="__('Fuel / charge %')" class="w-20 rounded border-gray-300 py-1 text-base" :data-testid="`ho-fuel-${l.rental_unit}`" /></td>
              <td v-if="isReturn" :class="td"><input v-model="l.notes" :aria-label="__('Notes')" class="w-full rounded border-gray-300 py-1 text-base" /></td>
            </tr>
          </tbody>
        </table>
        <div class="mt-3 flex gap-2">
          <Button variant="solid" :disabled="!picked.length" :loading="submitting" :label="submitLabel" data-testid="ho-submit" @click="submit" />
          <Button :label="__('Pick all')" @click="eligible.forEach((l) => (l.picked = true))" />
          <Button :label="geo ? __('Location stamped') : __('Stamp my location')" :disabled="!!geo" data-testid="ho-locate" @click="locate" />
        </div>
        <div v-if="geo" class="mt-2 text-sm text-ink-gray-5" data-testid="ho-geo">
          {{ geo.latitude.toFixed(5) }}, {{ geo.longitude.toFixed(5) }} (±{{ Math.round(geo.accuracy) }} m)
        </div>
      </template>

      <template v-if="booking.history.length">
        <h3 class="mb-2 mt-6 font-semibold">{{ __('History') }}</h3>
        <div v-for="h in booking.history" :key="h.name" class="flex gap-3 py-1 text-ink-gray-7" data-testid="ho-history">
          <span class="w-24">{{ __(h.handover_type) }}</span>
          <span>{{ fmtDate(h.posted_on, true) }}</span>
          <Badge v-if="h.is_late" :label="__('Late {0} min', [h.late_minutes])" theme="orange" />
          <Button size="sm" :label="__('Print')" data-testid="ho-print" @click="print(h.name)" />
        </div>
      </template>
    </template>

    <template v-else>
      <div class="grid gap-6 md:grid-cols-2">
        <section v-for="(list, key) in today" :key="key">
          <h3 class="mb-2 font-semibold">{{ key === 'outgoing' ? __('To hand out') : __('To take back') }}</h3>
          <div v-for="r in list" :key="r.name" class="flex justify-between border-b py-1.5" :data-testid="`ho-${key}`">
            <button class="text-ink-blue-3 hover:underline" @click="open(r.name)">{{ r.name }}</button>
            <span class="text-ink-gray-5">{{ fmtDate(key === 'outgoing' ? r.from_datetime : r.to_datetime, true) }}</span>
          </div>
          <p v-if="!list.length" class="text-ink-gray-5">{{ __('Nothing due.') }}</p>
        </section>
      </div>
    </template>
  </div>
</template>

<script setup>
import { Badge, Button, FormControl } from 'frappe-ui'
import { computed, onMounted, ref } from 'vue'
import { useRoute } from 'vue-router'
import PageHeader from '../components/PageHeader.vue'
import NfcButton from '../components/NfcButton.vue'
import Tip from '../components/Tip.vue'
import ScanButton from '../components/ScanButton.vue'
import StatusBadge from '../components/StatusBadge.vue'
import { api } from '../lib/api'
import { apiWrite, cached, isNetworkError } from '../lib/outbox'
import { printDoc } from '../lib/print'
import { fmtDate } from '../lib/format'
import { __ } from '../lib/translate'

const CONDITIONS = ['Good', 'Damaged', 'Missing']
const th = 'bg-surface-gray-1 px-2.5 py-1.5 text-start text-sm font-medium text-ink-gray-5'
const td = 'border-b px-2.5 py-2 text-ink-gray-7'

const code = ref('')
const booking = ref(null)
const today = ref({ outgoing: [], incoming: [] })
const loading = ref(false)
const submitting = ref(false)
const error = ref('')
const message = ref('')
const geo = ref(null)
const stale = ref(false)

const isReturn = computed(() => booking.value?.next_step === 'Return')
const eligible = computed(() => (booking.value?.lines || []).filter((l) => !l.queued && (isReturn.value ? l.out : !l.out)))
const picked = computed(() => eligible.value.filter((l) => l.picked))
const submitLabel = computed(() =>
  isReturn.value ? __('Take back {0}', [picked.value.length]) : __('Hand out {0}', [picked.value.length]),
)

const errText = (e) => e.messages?.[0] || e.message || __('Something went wrong')

function load(state) {
  booking.value = state
  for (const l of state.lines) {
    l.picked = false
    l.condition = 'Good'
    l.notes = ''
    l.fuel_level = ''
  }
  geo.value = null
}

function locate() {
  error.value = ''
  if (!navigator.geolocation) {
    error.value = __('This device cannot share its location')
    return
  }
  navigator.geolocation.getCurrentPosition(
    (p) => (geo.value = { latitude: p.coords.latitude, longitude: p.coords.longitude, accuracy: p.coords.accuracy }),
    () => (error.value = __('Location was not shared')),
    { enableHighAccuracy: true, timeout: 10000 },
  )
}

function matchLine(c) {
  const v = c.trim().toLowerCase()
  return eligible.value.find((l) => [l.rental_unit, l.serial_no, l.barcode, l.nfc_tag, l.unit_name].some((x) => x && String(x).toLowerCase() === v))
}

function onScan(value) {
  code.value = value
  lookup()
}

async function lookup() {
  error.value = ''
  message.value = ''
  const c = code.value.trim()
  if (!c) return
  if (booking.value) {
    const line = matchLine(c)
    if (line) {
      line.picked = true
      code.value = ''
      return
    }
  }
  loading.value = true
  try {
    const state = await api('ops.find_booking', { code: c })
    if (!state) error.value = __('No open booking found for {0}', [c])
    else {
      load(state)
      const line = matchLine(c)
      if (line) line.picked = true
    }
    code.value = ''
  } catch (e) {
    if (isNetworkError(e)) return open(c) // offline: the copy saved when the list loaded, if there is one
    error.value = errText(e)
  } finally {
    loading.value = false
  }
}

async function open(name) {
  error.value = ''
  try {
    const r = await cached(`handover:${name}`, () => api('ops.handover_state', { name }))
    stale.value = r.stale
    load(r.value)
  } catch (e) {
    error.value = errText(e)
  }
}

async function print(name) {
  try {
    await printDoc('Rental Handover', name)
  } catch (e) {
    error.value = errText(e)
  }
}

async function submit() {
  submitting.value = true
  error.value = ''
  const lines = picked.value.map((l) => ({
    rental_unit: l.rental_unit,
    qty: l.qty,
    ...(l.fuel_level !== '' && l.fuel_level != null ? { fuel_level: Number(l.fuel_level) } : {}),
    ...(isReturn.value ? { condition: l.condition, notes: l.notes } : {}),
  }))
  try {
    const label = `${isReturn.value ? __('Return') : __('Check-out')} ${booking.value.name}`
    const out = await apiWrite(isReturn.value ? 'booking.checkin' : 'booking.checkout', { name: booking.value.name, lines: JSON.stringify(lines), ...(geo.value || {}) }, label)
    if (out.queued) {
      // Offline: the lines count as done on this screen; the server gets them when the connection returns.
      picked.value.forEach((l) => {
        l.queued = true
        l.picked = false
      })
      message.value = __('Saved on this device. It is sent when you are back online.')
      return
    }
    message.value = __('{0} saved', [out.name])
    load(await api('ops.handover_state', { name: booking.value.name }))
  } catch (e) {
    error.value = errText(e)
  } finally {
    submitting.value = false
  }
}

function reset() {
  booking.value = null
  stale.value = false
  message.value = ''
  error.value = ''
  loadToday()
}

async function loadToday() {
  try {
    const r = await cached('handovers-today', () => api('ops.todays_handovers'))
    today.value = r.value
    stale.value = r.stale
    if (!r.stale) {
      // Keep a copy of each due booking so hand-overs still work if the signal drops.
      for (const row of [...r.value.outgoing, ...r.value.incoming])
        cached(`handover:${row.name}`, () => api('ops.handover_state', { name: row.name })).catch(() => {})
    }
  } catch (e) {
    error.value = errText(e)
  }
}

const route = useRoute()
onMounted(() => (route.query.booking ? open(route.query.booking) : loadToday()))
</script>
