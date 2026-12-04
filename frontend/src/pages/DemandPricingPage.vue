<template>
  <PageHeader :title="__('Demand pricing')" />
  <div class="min-w-0 flex-1 overflow-auto px-4 py-3" data-testid="demand-pricing-page">
    <div v-if="error" class="mb-3 rounded bg-red-50 p-2.5 text-red-700" data-testid="dp-error">{{ error }}</div>

    <h2 class="mb-1 text-base font-semibold">{{ __('Occupancy mark-ups') }}</h2>
    <p class="mb-2 text-sm text-ink-gray-5">{{ __('Raise the price when most units are already booked in the requested period. The highest threshold reached wins.') }}</p>
    <p v-if="loaded && !occupancy.length" class="mb-2 text-ink-gray-5" data-testid="occ-empty">{{ __('No occupancy rules yet.') }}</p>
    <table v-if="occupancy.length" class="mb-3 w-full max-w-4xl border-collapse">
      <thead><tr><th v-for="h in ['Rule', 'Rental type', 'From occupancy %', 'Price increase %', '']" :key="h" :class="th">{{ __(h) }}</th></tr></thead>
      <tbody>
        <tr v-for="r in occupancy" :key="r.name" data-testid="occ-row">
          <td :class="td">{{ r.rule_name }}</td>
          <td :class="td">{{ r.rental_type || __('All') }}</td>
          <td :class="td">{{ r.min_occupancy_pct }}</td>
          <td :class="td">+{{ r.markup_pct }}</td>
          <td :class="td"><Button v-if="canEdit" size="sm" :label="r.enabled ? __('Turn off') : __('Turn on')" @click="toggle('occupancy', r)" /></td>
        </tr>
      </tbody>
    </table>
    <form v-if="canEdit" class="mb-8 grid max-w-3xl grid-cols-2 gap-3" data-testid="occ-form" @submit.prevent="addOccupancy">
      <FormControl v-model="of.rule_name" type="text" :label="__('Rule name')" data-testid="occ-name" />
      <FormControl v-model="of.rental_type" type="select" :label="__('Rental type')" :options="opt(options.rental_types, __('All'))" />
      <FormControl v-model="of.min_occupancy_pct" type="number" :label="__('From occupancy %')" data-testid="occ-min" />
      <FormControl v-model="of.markup_pct" type="number" :label="__('Price increase %')" data-testid="occ-markup" />
      <div class="col-span-2"><Button type="submit" variant="solid" :label="__('Add rule')" data-testid="occ-add" /></div>
    </form>

    <h2 class="mb-1 text-base font-semibold">{{ __('Rate agreements') }}</h2>
    <p class="mb-2 text-sm text-ink-gray-5">{{ __('A negotiated discount for one customer or a whole customer group, optionally for one rental type and a date range. The best agreement wins; it adds to the other automatic discounts.') }}</p>
    <p v-if="loaded && !agreements.length" class="mb-2 text-ink-gray-5" data-testid="agr-empty">{{ __('No rate agreements yet.') }}</p>
    <table v-if="agreements.length" class="mb-3 w-full max-w-5xl border-collapse">
      <thead><tr><th v-for="h in ['Agreement', 'Customer', 'Customer group', 'Rental type', 'Discount %', 'Valid', '']" :key="h" :class="th">{{ __(h) }}</th></tr></thead>
      <tbody>
        <tr v-for="a in agreements" :key="a.name" data-testid="agr-row">
          <td :class="td">{{ a.agreement_name }}</td>
          <td :class="td">{{ a.customer || '-' }}</td>
          <td :class="td">{{ a.customer_group || '-' }}</td>
          <td :class="td">{{ a.rental_type || __('All') }}</td>
          <td :class="td">{{ a.discount_pct }}</td>
          <td :class="td">{{ a.valid_from || '…' }} – {{ a.valid_to || '…' }}</td>
          <td :class="td"><Button v-if="canEdit" size="sm" :label="a.enabled ? __('Turn off') : __('Turn on')" @click="toggle('agreement', a)" /></td>
        </tr>
      </tbody>
    </table>
    <form v-if="canEdit" class="mb-8 grid max-w-3xl grid-cols-2 gap-3" data-testid="agr-form" @submit.prevent="addAgreement">
      <FormControl v-model="af.agreement_name" type="text" :label="__('Agreement name')" data-testid="agr-name" />
      <FormControl v-model="af.discount_pct" type="number" :label="__('Discount %')" data-testid="agr-pct" />
      <FormControl v-model="af.customer" type="text" :label="__('Customer')" data-testid="agr-customer" />
      <FormControl v-model="af.customer_group" type="text" :label="__('Customer group')" data-testid="agr-group" />
      <FormControl v-model="af.valid_from" type="date" :label="__('Valid from')" />
      <FormControl v-model="af.valid_to" type="date" :label="__('Valid to')" />
      <div class="col-span-2"><Button type="submit" variant="solid" :label="__('Add agreement')" data-testid="agr-add" /></div>
    </form>

    <h2 class="mb-1 text-base font-semibold">{{ __('Price suggestions') }}</h2>
    <p class="mb-2 text-sm text-ink-gray-5">{{ __('Utilisation of the coming weeks and a hint to raise or lower prices. Nothing changes until you do it.') }}</p>
    <p v-if="loaded && !suggestions.length" class="text-ink-gray-5">{{ __('No rental types yet.') }}</p>
    <table v-if="suggestions.length" class="w-full max-w-4xl border-collapse">
      <thead><tr><th v-for="h in ['Rental type', 'Week of', 'Utilisation %', 'Suggestion']" :key="h" :class="th">{{ __(h) }}</th></tr></thead>
      <tbody>
        <tr v-for="s in suggestions" :key="s.rental_type + s.week_start" data-testid="sug-row">
          <td :class="td">{{ s.rental_type }}</td>
          <td :class="td">{{ s.week_start }}</td>
          <td :class="td">{{ s.utilisation }}</td>
          <td :class="td">{{ hint(s) }}</td>
        </tr>
      </tbody>
    </table>
  </div>
</template>

<script setup>
import { Button, FormControl } from 'frappe-ui'
import { onMounted, reactive, ref } from 'vue'
import PageHeader from '../components/PageHeader.vue'
import { api } from '../lib/api'
import { __ } from '../lib/translate'

const th = 'bg-surface-gray-1 px-2.5 py-1.5 text-start text-sm font-medium text-ink-gray-5'
const td = 'border-b px-2.5 py-2 text-ink-gray-7'
const occupancy = ref([])
const agreements = ref([])
const suggestions = ref([])
const canEdit = ref(false)
const loaded = ref(false)
const error = ref('')
const options = reactive({ rental_types: [] })
const opt = (values, placeholder) => [{ label: placeholder, value: '' }, ...values.map((v) => ({ label: v, value: v }))]
const blankOcc = () => ({ rule_name: '', rental_type: '', min_occupancy_pct: 80, markup_pct: 10 })
const blankAgr = () => ({ agreement_name: '', discount_pct: 10, customer: '', customer_group: '', valid_from: '', valid_to: '' })
const of = reactive(blankOcc())
const af = reactive(blankAgr())
const errText = (e) => e.messages?.[0] || e.message || __('Something went wrong')
const hint = (s) =>
  s.action === 'raise' ? __('Raise about {0}%', [s.suggested_pct]) : s.action === 'lower' ? __('Offer about {0}% off', [s.suggested_pct]) : __('Keep')

async function load() {
  try {
    const [rules, sug] = await Promise.all([api('demand_pricing.demand_rules'), api('demand_pricing.price_suggestions')])
    occupancy.value = rules.occupancy_rules
    agreements.value = rules.agreements
    canEdit.value = rules.can_edit
    suggestions.value = sug
    loaded.value = true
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
const addOccupancy = () =>
  run(async () => {
    await api('demand_pricing.save_occupancy_rule', {
      rule_name: of.rule_name,
      rental_type: of.rental_type || undefined,
      min_occupancy_pct: Number(of.min_occupancy_pct),
      markup_pct: Number(of.markup_pct),
    })
    Object.assign(of, blankOcc())
  })
const addAgreement = () =>
  run(async () => {
    await api('demand_pricing.save_agreement', {
      agreement_name: af.agreement_name,
      discount_pct: Number(af.discount_pct),
      customer: af.customer || undefined,
      customer_group: af.customer_group || undefined,
      valid_from: af.valid_from || undefined,
      valid_to: af.valid_to || undefined,
    })
    Object.assign(af, blankAgr())
  })
const toggle = (kind, r) => run(() => api('demand_pricing.toggle_demand_rule', { kind, name: r.name, enabled: r.enabled ? 0 : 1 }))
onMounted(async () => {
  load()
  try {
    Object.assign(options, await api('booking.list_options'))
  } catch {
    /* selects stay empty */
  }
})
</script>
