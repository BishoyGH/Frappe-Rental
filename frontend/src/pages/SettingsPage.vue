<template>
  <PageHeader :title="__('Settings')" />
  <div class="min-w-0 flex-1 overflow-auto px-4 py-3">
    <div v-if="error" class="mb-3 rounded bg-red-50 p-2.5 text-red-700" data-testid="st-error">{{ error }}</div>
    <div v-if="message" class="mb-3 rounded bg-green-50 p-2.5 text-green-800" data-testid="st-message">{{ message }}</div>

    <h2 class="mb-2 text-base font-semibold">{{ __('Notifications') }}</h2>
    <p class="mb-3 text-ink-gray-6">
      {{ __('Staff are alerted in the app by role. Turn on email for the roles that should also get a message.') }}
    </p>

    <table class="mb-3 w-full max-w-3xl border-collapse" data-testid="st-rules">
      <thead>
        <tr>
          <th :class="th">{{ __('Event') }}</th>
          <th :class="th">{{ __('Role') }}</th>
          <th :class="th">{{ __('In-app') }}</th>
          <th :class="th">{{ __('Email') }}</th>
          <th v-if="data.can_edit" :class="th" />
        </tr>
      </thead>
      <tbody>
        <tr v-for="(r, i) in rules" :key="i" data-testid="st-rule">
          <td :class="td">
            <select v-if="data.can_edit" v-model="r.event" :aria-label="__('Event')" class="rounded border-gray-300 py-1 text-base">
              <option v-for="e in data.events" :key="e" :value="e">{{ eventLabel(e) }}</option>
            </select>
            <span v-else>{{ eventLabel(r.event) }}</span>
          </td>
          <td :class="td">
            <select v-if="data.can_edit" v-model="r.role" :aria-label="__('Role')" class="rounded border-gray-300 py-1 text-base">
              <option v-for="role in data.roles" :key="role" :value="role">{{ role }}</option>
            </select>
            <span v-else>{{ r.role }}</span>
          </td>
          <td :class="td"><input v-model="r.in_app" :aria-label="__('In-app')" type="checkbox" :true-value="1" :false-value="0" :disabled="!data.can_edit" /></td>
          <td :class="td"><input v-model="r.email" :aria-label="__('Email')" type="checkbox" :true-value="1" :false-value="0" :disabled="!data.can_edit" /></td>
          <td v-if="data.can_edit" :class="td"><Button variant="ghost" :label="__('Remove')" @click="rules.splice(i, 1)" /></td>
        </tr>
      </tbody>
    </table>
    <div v-if="data.can_edit" class="mb-6 flex gap-2">
      <Button :label="__('Add rule')" data-testid="st-add" @click="add" />
      <Button variant="solid" :label="__('Save')" :loading="saving" data-testid="st-save" @click="save" />
    </div>

    <h2 class="mb-2 text-base font-semibold">{{ __('Message limits and escalation') }}</h2>
    <form class="mb-6 grid max-w-3xl grid-cols-2 gap-3" data-testid="st-limits" @submit.prevent="saveLimits">
      <FormControl v-model="limits.quiet_hours_start" type="time" :label="__('Quiet hours start')" :disabled="!data.can_edit" data-testid="st-quiet-start" />
      <FormControl v-model="limits.quiet_hours_end" type="time" :label="__('Quiet hours end')" :disabled="!data.can_edit" data-testid="st-quiet-end" />
      <FormControl v-model="limits.outbound_limit_per_hour" type="number" :label="__('Messages per customer per hour (0 = no limit)')" :disabled="!data.can_edit" data-testid="st-cap" />
      <FormControl v-model="limits.escalate_after_hours" type="number" :label="__('Escalate unread alerts after (hours, 0 = off)')" :disabled="!data.can_edit" data-testid="st-escalate" />
      <div v-if="data.can_edit" class="col-span-2"><Button type="submit" variant="solid" :label="__('Save limits')" :loading="saving" data-testid="st-save-limits" /></div>
    </form>

    <h2 class="mb-2 text-base font-semibold">{{ __('Branding') }}</h2>
    <form class="mb-6 grid max-w-3xl grid-cols-2 gap-3" data-testid="st-brand" @submit.prevent="saveBrand">
      <FormControl v-model="brandForm.name" type="text" :label="__('Brand name')" :disabled="!data.can_edit" data-testid="st-brand-name" />
      <FormControl v-model="brandForm.color" type="text" :label="__('Accent colour (like #2563eb)')" :disabled="!data.can_edit" data-testid="st-brand-color" />
      <FormControl v-model="brandForm.logo" class="col-span-2" type="text" :label="__('Logo link (an uploaded file or https address)')" :disabled="!data.can_edit" data-testid="st-brand-logo" />
      <div v-if="data.can_edit" class="col-span-2"><Button type="submit" variant="solid" :label="__('Save branding')" :loading="saving" data-testid="st-save-brand" /></div>
    </form>

    <h2 class="mb-2 text-base font-semibold">{{ __('Reports, archive and hourly rates') }}</h2>
    <form class="mb-6 max-w-3xl space-y-3" data-testid="st-options" @submit.prevent="saveOptions">
      <p class="text-ink-gray-6">{{ __('Choose which report packs show on the Business reports page. The core pack is always on.') }}</p>
      <div class="flex flex-wrap gap-x-5 gap-y-1" data-testid="st-packs">
        <label v-for="p in options.packs" :key="p.key" class="flex items-center gap-1.5">
          <input v-model="p.on" type="checkbox" :disabled="!data.can_edit || p.core" :data-testid="`st-pack-${p.key}`" />
          <span>{{ p.icon }} {{ p.label }}</span>
        </label>
      </div>
      <div class="grid grid-cols-2 gap-3">
        <FormControl v-model="options.archive_after_days" type="number" :label="__('Archive finished bookings after (days, 0 = off)')" :disabled="!data.can_edit" data-testid="st-archive-days" />
        <label class="flex items-end gap-1.5 pb-1.5">
          <input v-model="options.archive_with_invoices" type="checkbox" :true-value="1" :false-value="0" :disabled="!data.can_edit" data-testid="st-archive-invoices" />
          <span>{{ __('Archive bookings that have paid invoices too') }}</span>
        </label>
      </div>
      <p class="text-ink-gray-6">
        {{ __('What an hour of work costs is set per contract, provider or rental type.') }}
        <router-link :to="{ name: 'RateRules' }" class="text-ink-blue-3 hover:underline" data-testid="st-rate-rules">{{ __('Open rate rules') }}</router-link>
      </p>
      <Button v-if="data.can_edit" type="submit" variant="solid" :label="__('Save options')" :loading="saving" data-testid="st-save-options" />
    </form>

    <h2 class="mb-2 text-base font-semibold">{{ __('This device') }}</h2>
    <div class="mb-6 max-w-3xl space-y-2" data-testid="st-device">
      <p class="text-ink-gray-6">{{ __('These choices are kept on this phone or computer only.') }}</p>
      <div class="flex flex-wrap items-center gap-2">
        <Button v-if="lock.enabled.value" :label="__('Turn off biometric unlock')" data-testid="st-lock-off" @click="lock.disable()" />
        <Button v-else :label="__('Turn on biometric unlock')" :disabled="!lockOk" data-testid="st-lock-on" @click="turnOnLock" />
        <Tip :text="__('Asks for your fingerprint or face when the app opens and after it has been out of sight for two minutes. It does not replace signing in.')" />
        <span v-if="!lockOk" class="text-sm text-ink-gray-5">{{ __('This device has no fingerprint or face unlock, or the page is not on https.') }}</span>
      </div>
      <Button :label="__('Replay the tour')" data-testid="st-tour" @click="startTour" />
    </div>

    <h2 class="mb-2 text-base font-semibold">{{ __('My alerts') }}</h2>
    <p v-if="!data.alerts.length" class="text-ink-gray-5" data-testid="st-no-alerts">{{ __('No alerts yet.') }}</p>
    <ul v-else class="max-w-3xl divide-y rounded border" data-testid="st-alerts">
      <li v-for="a in data.alerts" :key="a.name" class="flex items-center gap-3 px-3 py-2" :class="a.read ? 'text-ink-gray-5' : 'font-medium'">
        <span class="flex-1">{{ a.subject }}</span>
        <span class="text-ink-gray-5">{{ fmtDate(a.creation, true) }}</span>
        <Button v-if="!a.read" variant="ghost" :label="__('Mark read')" @click="read(a)" />
      </li>
    </ul>
  </div>
</template>

<script setup>
import { Button, FormControl } from 'frappe-ui'
import { onMounted, ref } from 'vue'
import PageHeader from '../components/PageHeader.vue'
import Tip from '../components/Tip.vue'
import { api } from '../lib/api'
import { boot } from '../boot'
import * as lock from '../lib/biolock'
import { fmtDate } from '../lib/format'
import { start as startTour } from '../lib/tour'
import { __ } from '../lib/translate'

const th = 'border-b px-2 py-1.5 text-start font-medium text-ink-gray-6'
const td = 'border-b px-2 py-1.5'
const data = ref({ rules: [], events: [], roles: [], alerts: [], can_edit: false })
const rules = ref([])
const limits = ref({})
const error = ref('')
const message = ref('')
const saving = ref(false)
const lockOk = ref(false)
async function turnOnLock() {
  error.value = ''
  try {
    await lock.enable(boot.user || 'rental')
    message.value = __('Biometric unlock is on')
  } catch {
    error.value = __('Could not turn on biometric unlock')
  }
}
lock.supported().then((v) => (lockOk.value = v))

const LABELS = {
  damage_reported: 'Damage reported',
  sla_breached: 'SLA breached',
  housekeeping_overdue: 'Housekeeping overdue',
  unit_document_expiring: 'Unit document expiring',
  overdue: 'Return overdue',
  contract_signed: 'Contract signed',
  contract_notice: 'Contract notice period',
}
const eventLabel = (e) => __(LABELS[e] || e)

const brandForm = ref({ name: '', logo: '', color: '' })
const options = ref({ packs: [], archive_after_days: 0, archive_with_invoices: 0 })

async function load() {
  // fetch both first and assign together: the brand form must not be overwritten after the person starts typing
  const [d, b, o] = await Promise.all([api('alerts.get'), api('branding.get_brand'), api('desk_options.get')])
  options.value = o
  brandForm.value = { name: b.name === 'Rental' ? '' : b.name, logo: b.logo || '', color: b.color || '' }
  rules.value = d.rules.map((r) => ({ ...r }))
  limits.value = { ...d.limits }
  data.value = d
}
async function saveLimits() {
  saving.value = true
  error.value = message.value = ''
  try {
    await api('alerts.save_limits', { ...limits.value })
    message.value = __('Saved')
  } catch (e) {
    error.value = e.messages?.[0] || e.message
  } finally {
    saving.value = false
  }
}
async function saveOptions() {
  saving.value = true
  error.value = message.value = ''
  try {
    const o = options.value
    options.value = await api('desk_options.save', {
      archive_after_days: o.archive_after_days || 0,
      archive_with_invoices: o.archive_with_invoices ? 1 : 0,
      packs_off: JSON.stringify(o.packs.filter((p) => !p.on).map((p) => p.key)),
    })
    message.value = __('Saved')
  } catch (e) {
    error.value = e.messages?.[0] || e.message
  } finally {
    saving.value = false
  }
}
async function saveBrand() {
  saving.value = true
  error.value = message.value = ''
  try {
    await api('branding.save_brand', { ...brandForm.value })
    message.value = __('Saved. Reload the page to see the new look.')
  } catch (e) {
    error.value = e.messages?.[0] || e.message
  } finally {
    saving.value = false
  }
}
const add = () => rules.value.push({ event: data.value.events[0], role: data.value.roles[0], in_app: 1, email: 0 })
async function save() {
  saving.value = true
  error.value = message.value = ''
  try {
    await api('alerts.save', { rules: JSON.stringify(rules.value) })
    message.value = __('Saved')
    await load()
  } catch (e) {
    error.value = e.messages?.[0] || e.message
  } finally {
    saving.value = false
  }
}
async function read(a) {
  await api('alerts.mark_read', { name: a.name })
  a.read = 1
}
onMounted(load)
</script>
