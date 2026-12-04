<template>
  <PageHeader :title="__('Pricing rules')" />
  <div class="min-w-0 flex-1 overflow-auto px-4 py-3" data-testid="pricing-rules-page">
    <div v-if="error" class="mb-3 rounded bg-red-50 p-2.5 text-red-700" data-testid="pr-error">{{ error }}</div>

    <h2 class="mb-1 text-base font-semibold">{{ __('Tax rules') }}</h2>
    <p class="mb-2 text-sm text-ink-gray-5">{{ __('Exempt a customer group or customer from VAT, or use another tax template (for example a tourist tax) at one location. Empty fields match anything; the highest priority wins.') }}</p>
    <p v-if="loaded && !tax.length" class="mb-2 text-ink-gray-5" data-testid="tax-empty">{{ __('No tax rules yet.') }}</p>
    <table v-if="tax.length" class="mb-3 w-full max-w-5xl border-collapse">
      <thead><tr><th v-for="h in ['Rule', 'Effect', 'Location', 'Customer group', 'Customer', 'Priority', '']" :key="h" :class="th">{{ __(h) }}</th></tr></thead>
      <tbody>
        <tr v-for="r in tax" :key="r.name" data-testid="tax-row">
          <td :class="td">{{ r.rule_name }}</td>
          <td :class="td">{{ r.effect === 'Exempt' ? __('Exempt') : r.tax_template }}</td>
          <td :class="td">{{ r.location || '-' }}</td>
          <td :class="td">{{ r.customer_group || '-' }}</td>
          <td :class="td">{{ r.customer || '-' }}</td>
          <td :class="td">{{ r.priority }}</td>
          <td :class="td"><Button v-if="canEdit" size="sm" :label="r.enabled ? __('Turn off') : __('Turn on')" data-testid="tax-toggle" @click="toggleTax(r)" /></td>
        </tr>
      </tbody>
    </table>
    <form v-if="canEdit" class="mb-8 grid max-w-3xl grid-cols-2 gap-3" data-testid="tax-form" @submit.prevent="addTax">
      <FormControl v-model="tf.rule_name" type="text" :label="__('Rule name')" data-testid="tax-name" />
      <FormControl v-model="tf.effect" type="select" :label="__('Effect')" :options="effects" data-testid="tax-effect" />
      <FormControl v-if="tf.effect === 'Use template'" v-model="tf.tax_template" type="text" :label="__('Tax template')" data-testid="tax-template" />
      <FormControl v-model="tf.location" type="select" :label="__('Location')" :options="opt(options.locations, __('Any'))" data-testid="tax-location" />
      <FormControl v-model="tf.customer_group" type="text" :label="__('Customer group')" data-testid="tax-group" />
      <FormControl v-model="tf.customer" type="text" :label="__('Customer')" data-testid="tax-customer" />
      <FormControl v-model="tf.priority" type="number" :label="__('Priority')" data-testid="tax-priority" />
      <div class="col-span-2"><Button type="submit" variant="solid" :label="__('Add tax rule')" data-testid="tax-add" /></div>
    </form>

    <h2 class="mb-1 text-base font-semibold">{{ __('Packages') }}</h2>
    <p class="mb-2 text-sm text-ink-gray-5">{{ __('A package gives the rented items and some extras one price. Pick it on a booking to use it.') }}</p>
    <p v-if="loaded && !packages.length" class="mb-2 text-ink-gray-5" data-testid="pkg-empty">{{ __('No packages yet.') }}</p>
    <table v-if="packages.length" class="mb-3 w-full max-w-5xl border-collapse">
      <thead><tr><th v-for="h in ['Package', 'Rental type', 'Price', 'Includes', '']" :key="h" :class="th">{{ __(h) }}</th></tr></thead>
      <tbody>
        <tr v-for="p in packages" :key="p.name" data-testid="pkg-row">
          <td :class="td">{{ p.package_name }}<small v-if="p.description" class="block text-ink-gray-5">{{ p.description }}</small></td>
          <td :class="td">{{ p.rental_type }}</td>
          <td :class="td">{{ fmtMoney(p.price) }}</td>
          <td :class="td">{{ p.extras.map((e) => `${e.charge} × ${e.qty}`).join(', ') || '-' }}</td>
          <td :class="td"><Button v-if="canEdit" size="sm" :label="p.enabled ? __('Turn off') : __('Turn on')" data-testid="pkg-toggle" @click="togglePkg(p)" /></td>
        </tr>
      </tbody>
    </table>
    <form v-if="canEdit" class="grid max-w-3xl grid-cols-2 gap-3" data-testid="pkg-form" @submit.prevent="addPackage">
      <FormControl v-model="pf.package_name" type="text" :label="__('Package name')" data-testid="pkg-name" />
      <FormControl v-model="pf.rental_type" type="select" :label="__('Rental type')" :options="opt(options.rental_types, __('Choose'))" data-testid="pkg-type" />
      <FormControl v-model="pf.price" type="number" :label="__('Package price')" data-testid="pkg-price" />
      <FormControl v-model="pf.extra" type="text" :label="__('Included extra (charge name, optional)')" data-testid="pkg-extra" />
      <FormControl v-model="pf.description" type="text" :label="__('Description')" class="col-span-2" data-testid="pkg-desc" />
      <div class="col-span-2"><Button type="submit" variant="solid" :label="__('Add package')" data-testid="pkg-add" /></div>
    </form>
  </div>
</template>

<script setup>
import { Button, FormControl } from 'frappe-ui'
import { onMounted, reactive, ref } from 'vue'
import PageHeader from '../components/PageHeader.vue'
import { api } from '../lib/api'
import { fmtMoney } from '../lib/format'
import { __ } from '../lib/translate'

const th = 'bg-surface-gray-1 px-2.5 py-1.5 text-start text-sm font-medium text-ink-gray-5'
const td = 'border-b px-2.5 py-2 text-ink-gray-7'
const effects = [
  { label: __('Exempt'), value: 'Exempt' },
  { label: __('Use template'), value: 'Use template' },
]
const tax = ref([])
const packages = ref([])
const canEdit = ref(false)
const loaded = ref(false)
const error = ref('')
const options = reactive({ locations: [], rental_types: [] })
const opt = (values, placeholder) => [{ label: placeholder, value: '' }, ...values.map((v) => ({ label: v, value: v }))]
const blankTax = () => ({ rule_name: '', effect: 'Exempt', tax_template: '', location: '', customer_group: '', customer: '', priority: 0 })
const blankPkg = () => ({ package_name: '', rental_type: '', price: '', extra: '', description: '' })
const tf = reactive(blankTax())
const pf = reactive(blankPkg())
const errText = (e) => e.messages?.[0] || e.message || __('Something went wrong')

async function load() {
  try {
    const [t, p] = await Promise.all([api('pricing_rules.tax_rule_list'), api('pricing_rules.package_list')])
    tax.value = t.rows
    packages.value = p.rows
    canEdit.value = t.can_edit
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
const addTax = () =>
  run(async () => {
    await api('pricing_rules.save_tax_rule', { ...tf, priority: Number(tf.priority) || 0 })
    Object.assign(tf, blankTax())
  })
const toggleTax = (r) => run(() => api('pricing_rules.toggle_tax_rule', { name: r.name, enabled: r.enabled ? 0 : 1 }))
const addPackage = () =>
  run(async () => {
    await api('pricing_rules.save_package', {
      package_name: pf.package_name,
      rental_type: pf.rental_type,
      price: Number(pf.price),
      description: pf.description || undefined,
      extras: pf.extra.trim() ? [{ charge: pf.extra.trim(), qty: 1 }] : [],
    })
    Object.assign(pf, blankPkg())
  })
const togglePkg = (p) => run(() => api('pricing_rules.toggle_package', { name: p.name, enabled: p.enabled ? 0 : 1 }))
onMounted(async () => {
  load()
  try {
    Object.assign(options, await api('booking.list_options'))
  } catch {
    /* selects stay empty */
  }
})
</script>
