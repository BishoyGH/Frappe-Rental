<template>
  <PageHeader :title="__('Blocks')" />
  <div class="min-w-0 flex-1 overflow-auto px-4 py-3" data-testid="blocks">
    <p class="mb-3 max-w-3xl text-ink-gray-6">{{ __('Take a unit out of use for maintenance, cleaning or the owner. Bookings that overlap are listed so you can move them.') }}</p>
    <div class="mb-3 flex flex-wrap items-end gap-2">
      <FormControl v-model="f.unit" type="select" :label="__('Unit')" :options="units" data-testid="bl-unit" />
      <FormControl v-model="f.reason" type="select" :label="__('Reason')" :options="reasons" data-testid="bl-reason" />
      <FormControl v-model="f.from" type="datetime-local" :label="__('From')" data-testid="bl-from" />
      <FormControl v-model="f.to" type="datetime-local" :label="__('To')" data-testid="bl-to" />
      <FormControl v-model="f.notes" :label="__('Note')" data-testid="bl-notes" />
      <Button variant="solid" :label="__('Block unit')" :disabled="!f.unit || !f.from" :loading="busy" data-testid="bl-go" @click="create" />
    </div>
    <div v-if="error" class="mb-3 rounded bg-red-50 p-2.5 text-red-700" data-testid="bl-error">{{ error }}</div>
    <div v-if="clashes.length" class="mb-3 max-w-3xl rounded bg-orange-50 p-2.5 text-orange-800" data-testid="bl-clashes">
      <div class="font-medium">{{ __('Bookings that overlap the block:') }}</div>
      <router-link v-for="c in clashes" :key="c.name" :to="{ name: 'BookingDetail', params: { name: c.name } }" class="block underline">{{ c.name }} · {{ c.customer }} · {{ fmtDate(c.from_datetime, true) }} → {{ fmtDate(c.to_datetime, true) }}</router-link>
    </div>
    <p v-if="loaded && !blocks.length" class="text-ink-gray-5" data-testid="bl-empty">{{ __('No blocks in the next 90 days.') }}</p>
    <table v-if="blocks.length" class="w-full max-w-4xl border-collapse">
      <thead><tr><th v-for="h in ['Unit', 'Reason', 'From', 'To', 'Note', '']" :key="h" :class="th">{{ __(h) }}</th></tr></thead>
      <tbody>
        <tr v-for="b in blocks" :key="b.name" data-testid="bl-row">
          <td :class="td">{{ b.rental_unit }}</td><td :class="td">{{ __(b.reason) }}</td>
          <td :class="td">{{ fmtDate(b.from_datetime, true) }}</td><td :class="td">{{ b.to_datetime ? fmtDate(b.to_datetime, true) : __('open-ended') }}</td>
          <td :class="td">{{ b.notes }}</td>
          <td :class="td"><Button size="sm" :label="__('Remove')" data-testid="bl-remove" @click="remove(b.name)" /></td>
        </tr>
      </tbody>
    </table>
  </div>
</template>

<script setup>
import { Button, FormControl } from 'frappe-ui'
import { onMounted, ref } from 'vue'
import PageHeader from '../components/PageHeader.vue'
import { api } from '../lib/api'
import { fmtDate } from '../lib/format'
import { __ } from '../lib/translate'

const th = 'bg-surface-gray-1 px-2.5 py-1.5 text-start text-sm font-medium text-ink-gray-5'
const td = 'border-b px-2.5 py-2 text-ink-gray-7'
const reasons = ['Maintenance', 'Cleaning', 'Owner Use', 'Other'].map((r) => ({ label: __(r), value: r }))
const f = ref({ unit: '', reason: 'Maintenance', from: '', to: '', notes: '' })
const units = ref([{ label: '', value: '' }])
const blocks = ref([])
const clashes = ref([])
const loaded = ref(false)
const busy = ref(false)
const error = ref('')
const errText = (e) => e.messages?.[0] || e.message || __('Something went wrong')
const iso = (d) => d.toISOString().slice(0, 16).replace('T', ' ')

async function load() {
  const now = new Date()
  blocks.value = await api('blocks.block_list', { from_datetime: iso(now), to_datetime: iso(new Date(now.getTime() + 90 * 864e5)) })
  loaded.value = true
}
async function create() {
  busy.value = true
  error.value = ''
  try {
    const r = await api('blocks.create_block', {
      rental_unit: f.value.unit, reason: f.value.reason, from_datetime: f.value.from.replace('T', ' '),
      to_datetime: f.value.to ? f.value.to.replace('T', ' ') : undefined, notes: f.value.notes || undefined,
    })
    clashes.value = r.clashes
    await load()
  } catch (e) {
    error.value = errText(e)
  } finally {
    busy.value = false
  }
}
async function remove(name) {
  try {
    await api('blocks.remove_block', { name })
    await load()
  } catch (e) {
    error.value = errText(e)
  }
}
onMounted(async () => {
  try {
    const r = await api('setup.get_records', { doctype: 'Rental Unit', page_length: 200 })
    units.value = [{ label: '', value: '' }, ...(r.rows || []).map((u) => ({ label: u.unit_name || u.name, value: u.name }))]
    await load()
  } catch (e) {
    error.value = errText(e)
  }
})
</script>
