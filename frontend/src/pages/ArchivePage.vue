<template>
  <PageHeader
    :title="__('Archive')"
    icon="🗄️"
    :hint="__('Old finished bookings move here to keep the live lists fast. Nothing is lost: open an archived booking to read it, or restore it. Turn the daily job on with Archive finished bookings in Rental Settings.')"
  />
  <div class="min-w-0 flex-1 overflow-auto px-4 py-3" data-testid="archive">
    <div v-if="error" class="mb-3 rounded bg-red-50 p-2.5 text-red-700" data-testid="archive-error">{{ error }}</div>
    <div v-if="message" class="mb-3 rounded bg-green-50 p-2.5 text-green-800" data-testid="archive-message">{{ message }}</div>

    <div class="mb-4 flex max-w-3xl flex-wrap items-end gap-3 rounded border p-3" data-testid="archive-run">
      <FormControl v-model="days" type="number" :label="__('Archive bookings that ended more than (days) ago')" data-testid="archive-days" />
      <Button :label="__('Check what would move')" data-testid="archive-preview" @click="preview" />
      <Button variant="solid" :label="__('Archive now')" :disabled="!preview_ || !preview_.ready" data-testid="archive-now" @click="runNow" />
      <p v-if="preview_" class="basis-full text-ink-gray-6" data-testid="archive-preview-text">
        {{ __('{0} ready to move, {1} stay because something else depends on them.').replace('{0}', preview_.ready).replace('{1}', preview_.blocked) }}
        <span v-if="blockers">({{ blockers }})</span>
      </p>
      <p class="basis-full text-sm text-ink-gray-5">{{ __('Closed, cancelled and no-show bookings only. A booking with an invoice, contract visit or loyalty points stays where it is.') }}</p>
    </div>

    <div class="mb-3 flex items-end gap-3">
      <FormControl v-model="search" type="text" :label="__('Find an archived booking')" data-testid="archive-search" @keyup.enter="load" />
      <Button :label="__('Search')" data-testid="archive-search-btn" @click="load" />
      <span class="text-ink-gray-5" data-testid="archive-total">{{ __('{0} archived').replace('{0}', total) }}</span>
    </div>
    <p v-if="loaded && !rows.length" class="text-ink-gray-5" data-testid="archive-empty">{{ __('Nothing archived yet.') }}</p>
    <table v-if="rows.length" class="w-full max-w-5xl border-collapse">
      <thead><tr><th v-for="h in ['Booking', 'Customer', 'Status', 'Ended', 'Total', '']" :key="h" :class="th">{{ __(h) }}</th></tr></thead>
      <tbody>
        <tr v-for="r in rows" :key="r.booking" data-testid="archive-row">
          <td :class="td">{{ r.booking }}</td>
          <td :class="td">{{ r.customer }}</td>
          <td :class="td">{{ __(r.status) }}</td>
          <td :class="td">{{ fmtDate(r.to_datetime, true) }}</td>
          <td :class="td">{{ r.grand_total }} {{ r.currency }}</td>
          <td :class="td">
            <div class="flex gap-2">
              <Button size="sm" :label="__('View')" data-testid="archive-view" @click="view(r)" />
              <Button size="sm" :label="__('Restore')" data-testid="archive-restore" @click="restore(r)" />
            </div>
          </td>
        </tr>
      </tbody>
    </table>
    <div v-if="detail" class="mt-4 max-w-3xl rounded border p-3" data-testid="archive-detail">
      <h3 class="mb-1 font-semibold">{{ detail.booking.name }}</h3>
      <p class="text-ink-gray-6">{{ detail.booking.customer }} · {{ __(detail.booking.status) }} · {{ fmtDate(detail.booking.from_datetime, true) }} - {{ fmtDate(detail.booking.to_datetime, true) }}</p>
      <ul class="mt-2 list-disc ps-5 text-ink-gray-7">
        <li v-for="line in detail.booking.lines" :key="line.name">{{ line.rental_item }} × {{ line.qty }}</li>
      </ul>
      <p v-for="(list, doctype) in detail.records" :key="doctype" class="mt-1 text-sm text-ink-gray-5">{{ __(doctype) }}: {{ list.length }}</p>
    </div>
  </div>
</template>

<script setup>
import { Button, FormControl } from 'frappe-ui'
import { computed, onMounted, ref } from 'vue'
import PageHeader from '../components/PageHeader.vue'
import { api } from '../lib/api'
import { fmtDate } from '../lib/format'
import { __ } from '../lib/translate'

const th = 'bg-surface-gray-1 px-2.5 py-1.5 text-start text-sm font-medium text-ink-gray-5'
const td = 'border-b px-2.5 py-2 text-ink-gray-7'
const rows = ref([])
const total = ref(0)
const days = ref(730)
const search = ref('')
const preview_ = ref(null)
const detail = ref(null)
const loaded = ref(false)
const error = ref('')
const message = ref('')
const errText = (e) => e.messages?.[0] || e.message || __('Something went wrong')
const blockers = computed(() => Object.entries(preview_.value?.blockers || {}).map(([k, n]) => `${__(k)}: ${n}`).join(', '))

async function load() {
  const out = await api('booking_archive.archive_list', { search: search.value || undefined })
  rows.value = out.rows
  total.value = out.total
  if (!loaded.value && out.days) days.value = out.days
  loaded.value = true
}
async function run(fn, done) {
  error.value = message.value = ''
  try {
    await fn()
    if (done) message.value = done
  } catch (e) {
    error.value = errText(e)
  }
}
const preview = () => run(async () => (preview_.value = await api('booking_archive.archive_preview', { days: days.value })))
const runNow = () =>
  run(async () => {
    const out = await api('booking_archive.archive_run_now', { days: days.value })
    message.value = __('{0} bookings archived').replace('{0}', out.archived)
    preview_.value = null
    await load()
  })
const view = (r) => run(async () => (detail.value = await api('booking_archive.archive_get', { name: r.booking })))
const restore = (r) =>
  run(async () => {
    await api('booking_archive.archive_restore', { name: r.booking })
    detail.value = null
    await load()
  }, __('Booking restored'))
onMounted(() => load().catch((e) => (error.value = errText(e))))
</script>
