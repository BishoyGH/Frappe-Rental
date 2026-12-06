<template>
  <PageHeader
    :title="__('Seasons')"
    icon="📅"
    :hint="__('Date ranges for pricing and closing days: high season, holidays, feasts, fasts and school terms.')"
  />
  <div class="min-w-0 flex-1 overflow-auto px-4 py-3" data-testid="seasons-page">
    <p class="mb-2 text-sm text-ink-gray-5">{{ __('Seasons are date ranges that rate card rows can name, such as high season or a public holiday.') }}</p>
    <div v-if="error" class="mb-3 rounded bg-red-50 p-2.5 text-red-700" data-testid="season-error">{{ error }}</div>
    <div v-if="note" class="mb-3 rounded bg-green-50 p-2.5 text-green-700" data-testid="season-note">{{ note }}</div>
    <p v-if="loaded && !rows.length" class="mb-2 text-ink-gray-5" data-testid="season-empty">{{ __('No seasons yet.') }}</p>
    <table v-if="rows.length" class="mb-3 w-full max-w-4xl border-collapse">
      <thead><tr><th v-for="h in ['Season', 'From', 'To', 'Note']" :key="h" :class="th">{{ __(h) }}</th></tr></thead>
      <tbody>
        <tr v-for="r in rows" :key="r.name" data-testid="season-row">
          <td :class="td">{{ r.season_name }}</td>
          <td :class="td">{{ r.from_date }}</td>
          <td :class="td">{{ r.to_date }}</td>
          <td :class="td">{{ r.description || '' }}</td>
        </tr>
      </tbody>
    </table>
    <template v-if="canEdit">
      <form class="mb-8 grid max-w-3xl grid-cols-3 gap-3" data-testid="season-form" @submit.prevent="add">
        <FormControl v-model="sf.season_name" type="text" :label="__('Season name')" data-testid="season-name" />
        <FormControl v-model="sf.from_date" type="date" :label="__('From')" data-testid="season-from" />
        <FormControl v-model="sf.to_date" type="date" :label="__('To')" data-testid="season-to" />
        <div class="col-span-3"><Button type="submit" variant="solid" :label="__('Add season')" data-testid="season-add" /></div>
      </form>
      <h2 class="mb-1 text-base font-semibold">{{ __('Import holidays') }}</h2>
      <p class="mb-2 text-sm text-ink-gray-5">{{ __('Adds one season per holiday of an ERPNext holiday list. Running it again adds only new holidays.') }}</p>
      <form class="grid max-w-3xl grid-cols-3 items-end gap-3" data-testid="holiday-form" @submit.prevent="importList">
        <FormControl v-model="hf.list" type="select" :label="__('Holiday list')" :options="holidayOptions" data-testid="holiday-list" />
        <FormControl v-model="hf.prefix" type="text" :label="__('Name prefix (optional)')" data-testid="holiday-prefix" />
        <Button type="submit" variant="solid" :label="__('Import')" :disabled="!hf.list" data-testid="holiday-import" />
      </form>
      <h2 class="mb-1 mt-8 text-base font-semibold">{{ __('Coptic and Egyptian calendar') }}</h2>
      <p class="mb-2 max-w-3xl text-sm text-ink-gray-5">
        {{ __('Feasts, fasts, public holidays and school terms for a year. Dates follow the Orthodox Easter rule; correct any date in Rental Settings under Calendar overrides. Add them as seasons for pricing, or block units on the chosen days.') }}
      </p>
      <div class="mb-2 flex max-w-3xl items-end gap-3" data-testid="feast-form">
        <FormControl v-model="fy" type="number" :label="__('Year')" data-testid="feast-year" @change="loadFeasts" />
        <Button :label="__('Show')" data-testid="feast-show" @click="loadFeasts" />
        <Button :label="__('Add all as seasons')" :disabled="!feasts.length" data-testid="feast-seasons" @click="feastSeasons" />
        <Button :label="__('Block units on selected days')" :disabled="!ticked.length" data-testid="feast-block" @click="feastBlock" />
      </div>
      <table v-if="feasts.length" class="mb-8 w-full max-w-4xl border-collapse" data-testid="feast-table">
        <thead><tr><th :class="th" /><th v-for="h in ['Event', 'Type', 'From', 'To']" :key="h" :class="th">{{ __(h) }}</th></tr></thead>
        <tbody>
          <tr v-for="f in feasts" :key="f.key" data-testid="feast-row">
            <td :class="td"><input v-model="ticked" type="checkbox" :value="f.key" :aria-label="f.name" /></td>
            <td :class="td">{{ f.name }} <span v-if="f.overridden" class="text-xs text-ink-gray-5">({{ __('corrected') }})</span></td>
            <td :class="td">{{ kindNames[f.kind] }}</td>
            <td :class="td">{{ fmtDate(f.from_date + ' 00:00:00') }} {{ f.from_date.slice(0, 4) }}</td>
            <td :class="td">{{ fmtDate(f.to_date + ' 00:00:00') }} {{ f.to_date.slice(0, 4) }}</td>
          </tr>
        </tbody>
      </table>
    </template>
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
const td = 'border-b px-2.5 py-2 text-ink-gray-7'
const rows = ref([])
const lists = ref([])
const canEdit = ref(false)
const loaded = ref(false)
const error = ref('')
const note = ref('')
const sf = reactive({ season_name: '', from_date: '', to_date: '' })
const hf = reactive({ list: '', prefix: '' })
const holidayOptions = computed(() => [{ label: __('Choose'), value: '' }, ...lists.value.map((v) => ({ label: v, value: v }))])
const errText = (e) => e.messages?.[0] || e.message || __('Something went wrong')

async function load() {
  try {
    const res = await api('demand_pricing.season_list')
    rows.value = res.rows
    lists.value = res.holiday_lists
    canEdit.value = res.can_edit
    loaded.value = true
  } catch (e) {
    error.value = errText(e)
  }
}
async function run(fn) {
  error.value = ''
  note.value = ''
  try {
    await fn()
    await load()
  } catch (e) {
    error.value = errText(e)
  }
}
const add = () =>
  run(async () => {
    await api('demand_pricing.save_season', { ...sf })
    Object.assign(sf, { season_name: '', from_date: '', to_date: '' })
  })
const importList = () =>
  run(async () => {
    const res = await api('demand_pricing.import_holidays', { holiday_list: hf.list, prefix: hf.prefix })
    note.value = __('{0} seasons added, {1} already there', [res.created.length, res.skipped])
  })
const fy = ref(String(new Date().getFullYear()))
const feasts = ref([])
const ticked = ref([])
const kindNames = { feast: __('Feast'), fast: __('Fast'), holiday: __('Public holiday'), term: __('School term') }
const loadFeasts = () =>
  run(async () => {
    feasts.value = (await api('calendars.events', { year: Number(fy.value) })).events
    ticked.value = []
  })
const feastSeasons = () =>
  run(async () => {
    const res = await api('calendars.import_seasons', { year: Number(fy.value) })
    note.value = __('{0} seasons added, {1} already there', [res.created.length, res.skipped])
  })
const feastBlock = () =>
  run(async () => {
    const res = await api('calendars.block_days', { year: Number(fy.value), keys: JSON.stringify(ticked.value) })
    note.value = __('{0} blocks added, {1} already there, {2} bookings clash', [res.created, res.skipped, res.clashes.length])
  })
onMounted(() => {
  load()
  loadFeasts()
})
</script>
