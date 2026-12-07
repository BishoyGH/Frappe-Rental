<template>
  <div class="mx-auto max-w-3xl px-4 py-6" data-testid="mc-detail">
    <router-link :to="{ name: 'MyContracts' }" class="text-sm text-ink-blue-3 hover:underline">← {{ __('My contracts') }}</router-link>
    <div v-if="error" class="my-3 rounded bg-red-50 p-2.5 text-red-700" data-testid="mc-error">{{ error }}</div>
    <div v-if="message" class="my-3 rounded bg-green-50 p-2.5 text-green-800" data-testid="mc-message">{{ message }}</div>

    <template v-if="c">
      <div class="my-3 flex flex-wrap items-center gap-3">
        <h1 class="text-xl font-semibold" data-testid="mc-name">{{ c.name }}</h1>
        <StatusBadge :status="c.status" />
        <span class="text-ink-gray-5">{{ fmtDate(c.start_date) }} → {{ c.open_ended ? __('open-ended') : fmtDate(c.end_date) }}</span>
      </div>

      <section v-if="c.terms_html" class="mb-4">
        <h2 class="mb-2 font-semibold">{{ __('Terms') }}</h2>
        <div class="prose max-h-96 overflow-auto rounded border p-3" data-testid="mc-terms" v-html="c.terms_html" />
      </section>

      <section v-if="c.awaiting_signature && c.can_sign" class="mb-4" data-testid="mc-sign">
        <h2 class="mb-2 font-semibold">{{ __('Sign this contract') }}</h2>
        <div class="space-y-2">
          <FormControl v-model="signer" type="text" :label="__('Type your full name to sign')" data-testid="mc-signer" />
          <label class="flex items-center gap-2 text-sm"><input v-model="draw" type="checkbox" data-testid="mc-draw" /> {{ __('Sign by drawing instead') }}</label>
          <SignaturePad v-if="draw" v-model="drawn" />
          <template v-if="c.require_otp">
            <FormControl v-model="otp" type="text" :label="__('Signing code from your email')" data-testid="mc-otp" />
            <Button :label="__('Email me a code')" :loading="busy" data-testid="mc-send-otp" @click="run(() => api('contract.request_otp', { name }), __('Code sent'))" />
          </template>
          <Button variant="solid" :label="__('Sign')" :loading="busy" data-testid="mc-sign-btn" @click="sign" />
        </div>
      </section>
      <p v-else-if="c.signed && c.status === 'Awaiting Signature'" class="mb-4 text-ink-gray-6" data-testid="mc-signed">{{ __('You signed. We will countersign shortly.') }}</p>

      <section v-if="c.allocations.length" class="mb-4">
        <h2 class="mb-2 font-semibold">{{ __('What is covered') }}</h2>
        <div v-for="a in c.allocations" :key="a.name" class="border-b py-1.5">{{ a.rental_unit || a.rental_item }} · {{ fmtDate(a.from_date) }} → {{ fmtDate(a.to_date) }}</div>
      </section>

      <section v-if="c.can_request_renewal || c.renewal_requests?.length" class="mb-4" data-testid="mc-renewal">
        <h2 class="mb-2 font-semibold">{{ __('Renew this contract') }}</h2>
        <div v-if="c.can_request_renewal" class="flex flex-wrap items-end gap-2">
          <FormControl v-model="renewTerm" type="number" :label="__('Months (optional)')" data-testid="mc-renew-term" />
          <FormControl v-model="renewNote" type="text" :label="__('Note (optional)')" data-testid="mc-renew-note" />
          <Button variant="solid" :label="__('Ask to renew')" :loading="busy" data-testid="mc-renew" @click="askRenew" />
        </div>
        <div v-for="r in c.renewal_requests" :key="r.name" class="border-b py-1.5" data-testid="mc-renewal-row">
          {{ fmtDate(r.creation) }} · <b>{{ __(r.status) }}</b><span v-if="r.decision_note" class="text-ink-gray-5"> · {{ r.decision_note }}</span>
        </div>
      </section>

      <section v-if="c.hour_pools?.length || c.hours?.length" class="mb-4" data-testid="mc-hours">
        <h2 class="mb-2 font-semibold">{{ __('Hours') }}</h2>
        <div v-for="p in c.hour_pools" :key="p.name" class="border-b py-1.5" data-testid="mc-pool">
          {{ __('Allowance') }}: {{ p.hours_logged }} / {{ p.capacity }} {{ __('h') }} · {{ __('left') }} <b>{{ p.remaining }}</b>
        </div>
        <div v-for="(h, i) in c.hours" :key="i" class="flex flex-wrap justify-between gap-2 border-b py-1.5" data-testid="mc-hours-row">
          <span>{{ fmtDate(h.event_date) }} · {{ h.provider_name || '-' }}</span>
          <span>{{ h.hours }} {{ __('h') }} × {{ fmtMoney(h.hourly_rate, h.currency) }} = <b>{{ fmtMoney(h.amount, h.currency) }}</b></span>
        </div>
      </section>

      <section v-if="c.meters" class="mb-4" data-testid="mc-meters">
        <h2 class="mb-2 font-semibold">{{ __('Meter use') }}</h2>
        <div v-if="c.meters.usage" class="mb-2" data-testid="mc-usage">
          <div class="flex justify-between text-sm">
            <span>{{ fmtDate(c.meters.usage.start) }} → {{ fmtDate(c.meters.usage.end) }}</span>
            <span>{{ c.meters.usage.used }} / {{ c.meters.usage.allowance }} {{ c.meters.usage.meter_unit }}</span>
          </div>
          <div class="mt-1 h-2 overflow-hidden rounded bg-surface-gray-2" role="progressbar" :aria-valuenow="c.meters.usage.percent" aria-valuemin="0" aria-valuemax="100">
            <div class="h-2" :class="c.meters.usage.near_limit ? 'bg-red-500' : 'bg-green-600'" :style="{ width: Math.min(c.meters.usage.percent, 100) + '%' }" />
          </div>
          <p v-if="c.meters.usage.extra > 0" class="mt-1 text-sm text-red-700" data-testid="mc-extra">{{ __('Above the allowance by') }} {{ c.meters.usage.extra }} {{ c.meters.usage.meter_unit }}</p>
          <p v-else-if="c.meters.usage.near_limit" class="mt-1 text-sm text-red-700">{{ __('You are close to your allowance.') }}</p>
        </div>
        <div v-for="m in c.meters.meters" :key="m.name" class="flex flex-wrap items-end gap-2 border-b py-1.5" data-testid="mc-meter">
          <span class="flex-1">{{ m.meter_label || m.name }} · {{ m.rental_unit }}<span class="block text-sm text-ink-gray-5">{{ __('Last reading') }}: {{ m.last_reading ?? '-' }} {{ m.meter_unit }}</span></span>
          <FormControl v-model="readings[m.name]" type="number" :placeholder="__('New reading')" data-testid="mc-reading" />
          <label class="text-sm text-ink-gray-6">{{ __('Photo of the meter') }}
            <input type="file" accept="image/jpeg,image/png" class="block text-sm" data-testid="mc-reading-photo" @change="pickPhoto(m, $event)" />
          </label>
          <Button :label="__('Send reading')" :loading="busy" data-testid="mc-send-reading" @click="sendReading(m)" />
        </div>
        <p v-if="c.meters.reading_frequency" class="mt-1 text-sm text-ink-gray-5">{{ __('Please send a reading') }} {{ __(c.meters.reading_frequency).toLowerCase() }}.</p>
      </section>

      <section v-if="c.incidents && c.incidents.length" class="mb-4" data-testid="mc-incidents">
        <h2 class="mb-2 font-semibold">{{ __('Security incidents') }}</h2>
        <div v-for="(i, n) in c.incidents" :key="n" class="border-b py-1.5" data-testid="mc-incident">
          <span class="font-medium">{{ i.post_name }}</span> · {{ __(i.severity) }} · {{ fmtDate(i.occurred_at, true) }}
          <p class="text-ink-gray-7">{{ i.description }}</p>
          <a v-if="i.photo" :href="i.photo" target="_blank" class="text-sm text-ink-blue-3 hover:underline">{{ __('Photo') }}</a>
        </div>
      </section>

      <section v-if="c.cleaning && c.cleaning.length" class="mb-4" data-testid="mc-cleaning">
        <h2 class="mb-2 font-semibold">{{ __('Cleaning visits') }}</h2>
        <div v-for="site in c.cleaning" :key="site.name" class="mb-2" data-testid="mc-clean-site">
          <div class="font-medium">{{ site.site_name }}<span v-if="site.area_sqm" class="ms-2 text-sm text-ink-gray-5">{{ site.area_sqm }} m2</span></div>
          <div v-for="v in site.visits" :key="v.name" class="flex items-center gap-2 border-b py-1" data-testid="mc-clean-visit">
            <span class="flex-1">{{ fmtDate(v.visit_date) }} · {{ __(v.kind) }}</span>
            <span :class="v.status === 'Missed' ? 'text-red-700' : 'text-green-700'">{{ __(v.status) }}</span>
            <span v-if="v.score">{{ v.score }} / 5</span>
          </div>
        </div>
      </section>

      <section v-if="c.can_request_service || c.visits.length" class="mb-4" data-testid="mc-visits">
        <h2 class="mb-2 font-semibold">{{ __('Visits and service') }}</h2>
        <div v-for="(v, i) in c.visits" :key="i" class="flex items-center justify-between border-b py-1.5">
          <span>{{ fmtDate(v.planned_date) }} · {{ v.visit_type }}<span v-if="v.notes" class="text-ink-gray-5"> – {{ v.notes }}</span></span>
          <StatusBadge :status="v.status" />
        </div>
        <div v-if="c.can_request_service" class="mt-3 flex items-end gap-2">
          <FormControl v-model="problem" type="text" :label="__('Need a visit? Describe the problem')" class="flex-1" data-testid="mc-problem" />
          <Button :label="__('Request service')" :loading="busy" data-testid="mc-request" @click="request" />
        </div>
      </section>

      <a v-if="c.has_pdf" :href="pdfUrl" class="text-ink-blue-3 hover:underline" data-testid="mc-pdf">{{ __('Download signed contract') }}</a>
    </template>
  </div>
</template>

<script setup>
import { Button, FormControl } from 'frappe-ui'
import { onMounted, ref } from 'vue'
import SignaturePad from '../components/SignaturePad.vue'
import StatusBadge from '../components/StatusBadge.vue'
import { api } from '../lib/api'
import { fmtDate, fmtMoney } from '../lib/format'
import { __ } from '../lib/translate'

const props = defineProps({ name: { type: String, required: true } })
const c = ref(null)
const busy = ref(false)
const error = ref('')
const message = ref('')
const signer = ref('')
const draw = ref(false)
const drawn = ref('')
const otp = ref('')
const problem = ref('')
const pdfUrl = `/api/method/frappe_rental.api.portal.download_contract?name=${encodeURIComponent(props.name)}`

const errText = (e) => e.messages?.[0] || e.message || __('Something went wrong')
async function run(fn, done) {
  busy.value = true
  error.value = ''
  message.value = ''
  try {
    await fn()
    if (done) message.value = done
  } catch (e) {
    error.value = errText(e)
  } finally {
    busy.value = false
  }
}
const readings = ref({})
const photos = ref({})
const renewTerm = ref('')
const renewNote = ref('')
const askRenew = () =>
  run(async () => {
    await api('contract.my_request_renewal', { name: props.name, term_months: renewTerm.value || undefined, note: renewNote.value || undefined })
    await load()
  }, __('Thank you. We will answer your renewal request soon.'))
const pickPhoto = (m, e) => {
  const f = e.target.files?.[0]
  if (!f) return delete photos.value[m.name]
  const r = new FileReader()
  r.onload = () => (photos.value[m.name] = { name: f.name, data: r.result })
  r.readAsDataURL(f)
}
const sendReading = async (m) => {
  let pending = false
  await run(async () => {
    if (readings.value[m.name] === undefined || readings.value[m.name] === '') throw new Error(__('Enter the meter reading'))
    const r = await api('metering.my_add_reading', { contract: props.name, meter: m.name, reading: readings.value[m.name], photo_name: photos.value[m.name]?.name, photo_data: photos.value[m.name]?.data })
    pending = r.review_status === 'Pending'
    readings.value[m.name] = ''
    delete photos.value[m.name]
    await load()
  }, __('Thank you. Your reading is recorded.'))
  if (pending) message.value = __('Thank you. We will check this reading before it counts.')
}
const load = async () => (c.value = await api('contract.my_contract', { name: props.name }))
const sign = () =>
  run(async () => {
    if (draw.value && !drawn.value) throw new Error(__('Draw your signature first'))
    await api('contract.sign', {
      name: props.name,
      signer_name: signer.value,
      signature: draw.value ? drawn.value : signer.value,
      signature_type: draw.value ? 'Drawn' : 'Typed',
      ...(otp.value ? { otp: otp.value } : {}),
    })
    await load()
  }, __('Thank you. Your signature is recorded.'))
const request = () =>
  run(async () => {
    await api('contract.request_service', { name: props.name, notes: problem.value })
    problem.value = ''
    await load()
  }, __('Request sent. We will be in touch.'))

onMounted(() => run(load))
</script>
