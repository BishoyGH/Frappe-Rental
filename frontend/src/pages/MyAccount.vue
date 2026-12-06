<template>
  <div class="mx-auto max-w-3xl px-4 py-6" data-testid="my-account">
    <div class="mb-4 flex items-center justify-between">
      <h1 class="text-xl font-semibold">{{ __('My account') }}</h1>
      <router-link :to="{ name: 'MyBookings' }" class="text-ink-blue-3 hover:underline">{{ __('My bookings') }}</router-link>
    </div>
    <div v-if="guest" class="rounded border p-4" data-testid="ma-login">
      <p class="mb-2">{{ __('Sign in to see your credit and points.') }}</p>
      <a :href="loginUrl" class="text-ink-blue-3 hover:underline">{{ __('Sign in') }}</a>
    </div>
    <template v-else>
      <div v-if="error" class="mb-3 rounded bg-red-50 p-2.5 text-red-700" data-testid="ma-error">{{ error }}</div>
      <div v-if="message" class="mb-3 rounded bg-green-50 p-2.5 text-green-800" data-testid="ma-message">{{ message }}</div>
      <div class="mb-4 grid grid-cols-2 gap-3">
        <div class="rounded border p-3"><div class="text-xs text-ink-gray-5">{{ __('Credit balance') }}</div><div class="text-2xl font-semibold" data-testid="ma-credit">{{ fmtMoney(credit.balance) }}</div></div>
        <div v-if="points.enabled" class="rounded border p-3">
          <div class="text-xs text-ink-gray-5">{{ __('Loyalty points') }}</div>
          <div class="text-2xl font-semibold" data-testid="ma-points">{{ points.points }}</div>
          <div class="text-sm text-ink-gray-5">{{ __('Worth {0}', [fmtMoney(points.worth)]) }}</div>
        </div>
      </div>

      <section class="mb-4 rounded border p-3" data-testid="ma-gift">
        <h2 class="mb-2 font-semibold">{{ __('Redeem a gift card') }}</h2>
        <div class="flex items-end gap-2">
          <FormControl v-model="code" type="text" :placeholder="__('XXXX-XXXX-XXXX')" data-testid="ma-code" />
          <Button variant="solid" :label="__('Redeem')" :disabled="!code" data-testid="ma-redeem" @click="redeemCard" />
        </div>
      </section>

      <section v-if="points.enabled && points.points > 0" class="mb-4 rounded border p-3" data-testid="ma-points-box">
        <h2 class="mb-2 font-semibold">{{ __('Use points as credit') }}</h2>
        <div class="flex items-end gap-2">
          <FormControl v-model="use" type="number" :label="__('Points')" class="w-32" data-testid="ma-use" />
          <Button :label="__('Convert to credit')" :disabled="!(use > 0)" data-testid="ma-convert" @click="redeemPoints" />
        </div>
      </section>

      <section v-if="referral.reward > 0" class="mb-4 rounded border p-3" data-testid="ma-referral">
        <h2 class="mb-1 font-semibold">{{ __('Refer a friend') }}</h2>
        <p class="text-ink-gray-6">{{ __('Share your code. You get {0} credit after their first rental.', [fmtMoney(referral.reward)]) }}</p>
        <p class="my-1 font-mono text-xl" data-testid="ma-code-mine">{{ referral.code }}</p>
        <p class="text-sm text-ink-gray-5">{{ __('Friends who rented: {0}. Earned: {1}', [referral.referred.length, fmtMoney(referral.earned)]) }}</p>
        <div class="mt-3 flex items-end gap-2">
          <FormControl v-model="friend" type="text" :label="__('Got a friend\'s code?')" data-testid="ma-friend" />
          <Button :label="__('Apply code')" :disabled="!friend" data-testid="ma-apply" @click="applyCode" />
        </div>
      </section>

      <section class="mb-4 rounded border p-3" data-testid="ma-documents">
        <h2 class="mb-2 font-semibold">{{ __('My documents') }}</h2>
        <p v-if="!docs.length" class="mb-2 text-ink-gray-5">{{ __('No documents uploaded yet.') }}</p>
        <div v-for="d in docs" :key="d.name" class="flex items-center justify-between border-b py-1.5" data-testid="ma-doc">
          <span>{{ __(d.document_type) }} <span v-if="d.note" class="text-sm text-ink-gray-5">· {{ d.note }}</span></span>
          <Badge :label="__(d.status)" :theme="{ Verified: 'green', Rejected: 'red' }[d.status] || 'orange'" />
        </div>
        <div class="mt-3 flex flex-wrap items-end gap-2">
          <FormControl v-model="docType" type="select" :options="docTypes" :label="__('Document type')" data-testid="ma-doc-type" />
          <FormControl v-model="docExpiry" type="date" :label="__('Expires on')" data-testid="ma-doc-expiry" />
          <input type="file" :aria-label="__('Choose a document to upload')" accept="image/*,application/pdf" data-testid="ma-doc-file" @change="pickDoc" />
          <Button variant="solid" :label="__('Upload')" :disabled="!docFile" data-testid="ma-doc-upload" @click="uploadDoc" />
        </div>
      </section>

      <section class="rounded border" data-testid="ma-statement">
        <h2 class="border-b px-3 py-2 font-semibold">{{ __('Credit statement') }}</h2>
        <p v-if="!credit.entries.length" class="p-3 text-ink-gray-5">{{ __('No credit movements yet') }}</p>
        <div v-for="e in credit.entries" :key="e.name" class="flex justify-between border-b px-3 py-1.5" data-testid="ma-entry">
          <span>{{ e.kind }} <span class="text-ink-gray-5">{{ e.note || '' }}</span></span>
          <span class="tabular-nums">{{ fmtMoney(e.amount) }}</span>
        </div>
      </section>
    </template>
  </div>
</template>

<script setup>
import { Badge, Button, FormControl } from 'frappe-ui'
import { computed, onMounted, ref } from 'vue'
import { boot } from '../boot'
import { api } from '../lib/api'
import { fmtMoney } from '../lib/format'
import { __ } from '../lib/translate'

const guest = computed(() => !boot.user || boot.user === 'Guest')
const loginUrl = computed(() => '/login?redirect-to=' + encodeURIComponent(window.location.pathname))
const credit = ref({ balance: 0, entries: [] })
const points = ref({ points: 0, worth: 0, enabled: false })
const referral = ref({ code: '', reward: 0, referred: [], earned: 0 })
const docs = ref([])
const docType = ref('ID card')
const docExpiry = ref('')
const docFile = ref('')
const docTypes = ['ID card', 'Passport', 'Driving licence', 'Other'].map((v) => ({ label: __(v), value: v }))
const error = ref('')
const message = ref('')
const code = ref('')
const use = ref('')
const friend = ref('')
const errText = (e) => e.messages?.[0] || e.message || __('Something went wrong')

async function load() {
  ;[credit.value, points.value, referral.value, docs.value] = await Promise.all([api('credit.statement'), api('loyalty.balance'), api('referral.mine'), api('customer_documents.mine')])
}
async function run(fn, done) {
  error.value = message.value = ''
  try {
    await fn()
    message.value = done
    await load()
  } catch (e) {
    error.value = errText(e)
  }
}
const redeemCard = () => run(async () => { await api('gift_card.redeem_card', { code: code.value }); code.value = '' }, __('Gift card added to your credit'))
const redeemPoints = () => run(async () => { await api('loyalty.redeem_points', { points: use.value }); use.value = '' }, __('Points converted to credit'))
const pickDoc = (e) => {
  const file = e.target.files?.[0]
  if (!file) return (docFile.value = '')
  const reader = new FileReader()
  reader.onload = () => (docFile.value = reader.result)
  reader.readAsDataURL(file)
}
const uploadDoc = () => run(async () => {
  await api('customer_documents.upload_document', { document_type: docType.value, file_data: docFile.value, expires_on: docExpiry.value || undefined })
  docFile.value = ''
}, __('Document uploaded. We will check it soon.'))
const applyCode = () => run(async () => { await api('referral.apply_code', { code: friend.value }); friend.value = '' }, __('Referral code applied'))

onMounted(async () => {
  if (guest.value) return
  try {
    await load()
  } catch (e) {
    error.value = errText(e)
  }
})
</script>
