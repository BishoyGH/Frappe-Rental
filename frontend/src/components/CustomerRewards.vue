<template>
  <section class="mb-4 max-w-3xl rounded border" data-testid="c360-rewards">
    <h3 class="border-b px-3 py-2 font-medium">{{ __('Credit, points and referrals') }}</h3>
    <div v-if="error" class="m-3 rounded bg-red-50 p-2.5 text-red-700" data-testid="rw-error">{{ error }}</div>
    <div class="grid grid-cols-3 gap-3 p-3">
      <div><div class="text-xs text-ink-gray-5">{{ __('Credit balance') }}</div><div class="text-xl font-semibold" data-testid="rw-credit">{{ fmtMoney(credit.balance) }}</div></div>
      <div><div class="text-xs text-ink-gray-5">{{ __('Loyalty points') }}</div><div class="text-xl font-semibold" data-testid="rw-points">{{ points.points }}</div></div>
      <div><div class="text-xs text-ink-gray-5">{{ __('Referral code') }}</div><div class="font-mono text-xl font-semibold" data-testid="rw-code">{{ referral.code }}</div></div>
    </div>
    <div class="flex flex-wrap items-end gap-2 border-t p-3">
      <FormControl v-model="amount" type="number" :label="__('Add credit')" class="w-32" data-testid="rw-amount" />
      <FormControl v-model="creditNote" type="text" :label="__('Note')" data-testid="rw-credit-note" />
      <Button :label="__('Add credit')" :disabled="!(amount > 0)" data-testid="rw-add-credit" @click="addCredit" />
    </div>
    <div class="flex flex-wrap items-end gap-2 border-t p-3">
      <FormControl v-model="adjust" type="number" :label="__('Adjust points (negative removes)')" class="w-48" data-testid="rw-adjust" />
      <FormControl v-model="pointsNote" type="text" :label="__('Note')" data-testid="rw-points-note" />
      <Button :label="__('Adjust points')" :disabled="!adjust" data-testid="rw-adjust-go" @click="adjustPoints" />
    </div>
    <div class="border-t p-3">
      <h4 class="mb-1 text-sm font-medium">{{ __('Credit statement') }}</h4>
      <p v-if="!credit.entries.length" class="text-ink-gray-5">{{ __('No credit movements yet') }}</p>
      <ul class="divide-y text-sm">
        <li v-for="e in credit.entries" :key="e.name" class="flex justify-between py-1" data-testid="rw-entry">
          <span>{{ e.kind }} <span class="text-ink-gray-5">{{ e.note || e.reference_name || '' }}</span></span>
          <span class="tabular-nums">{{ fmtMoney(e.amount) }}</span>
        </li>
      </ul>
      <p class="mt-2 text-sm text-ink-gray-5">{{ __('Friends referred: {0}. Earned: {1}', [referral.referred.length, fmtMoney(referral.earned)]) }}</p>
    </div>
  </section>
</template>

<script setup>
import { Button, FormControl } from 'frappe-ui'
import { onMounted, ref } from 'vue'
import { api } from '../lib/api'
import { fmtMoney } from '../lib/format'
import { __ } from '../lib/translate'

const props = defineProps({ customer: { type: String, required: true } })
const credit = ref({ balance: 0, entries: [] })
const points = ref({ points: 0 })
const referral = ref({ code: '', referred: [], earned: 0 })
const error = ref('')
const amount = ref('')
const creditNote = ref('')
const adjust = ref('')
const pointsNote = ref('')
const errText = (e) => e.messages?.[0] || e.message || __('Something went wrong')

async function load() {
  try {
    const c = props.customer
    ;[credit.value, points.value, referral.value] = await Promise.all([
      api('credit.statement', { customer: c, limit: 10 }),
      api('loyalty.balance', { customer: c }),
      api('referral.mine', { customer: c }),
    ])
  } catch (e) {
    error.value = errText(e)
  }
}
async function run(fn) {
  error.value = ''
  try {
    await fn()
    await load()
  } catch (e) {
    error.value = errText(e)
  }
}
const addCredit = () =>
  run(async () => {
    await api('credit.add_credit', { customer: props.customer, amount: amount.value, note: creditNote.value || undefined })
    amount.value = creditNote.value = ''
  })
const adjustPoints = () =>
  run(async () => {
    await api('loyalty.adjust_points', { customer: props.customer, points: adjust.value, note: pointsNote.value || undefined })
    adjust.value = pointsNote.value = ''
  })
onMounted(load)
</script>
