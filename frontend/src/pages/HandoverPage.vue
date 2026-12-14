<template>
  <PageHeader :title="__('Handover')" :hint="__('Check units out to the customer or take them back.')" />
  <div class="flex-1 space-y-4 overflow-auto p-4 text-sm">
    <form class="flex flex-wrap items-end gap-3" @submit.prevent="load()">
      <label>{{ __('Order') }}<br /><input :aria-label="__('Order')" v-model="order" required :class="inputClass" data-testid="ho-order" /></label>
      <label>{{ __('Kind') }}<br />
        <select :aria-label="__('Kind')" v-model="kind" :class="inputClass" data-testid="ho-kind"><option value="Check-out">{{ __('Check-out') }}</option><option value="Return">{{ __('Return') }}</option></select>
      </label>
      <Button type="submit" data-testid="ho-load">{{ __('Load') }}</Button>
    </form>
    <ErrorLine :message="error" />
    <p v-if="done" class="rounded bg-surface-green-2 px-3 py-2" data-testid="ho-done">{{ __('Done') }}: {{ done }}</p>
    <template v-if="form">
      <h2 class="font-semibold">{{ form.customer }}</h2>
      <table class="w-full">
        <tr v-for="u in rows" :key="u.rental_unit" class="border-t">
          <td class="p-2"><label><input v-model="u.on" type="checkbox" /> {{ u.rental_unit }}</label></td>
          <td class="p-2"><select v-model="u.condition" :class="inputClass" :aria-label="__('Condition')"><option v-for="c in ['Good', 'Damaged', 'Missing']" :key="c" :value="c">{{ __(c) }}</option></select></td>
          <td class="p-2"><input v-model="u.meter_reading" type="number" :placeholder="__('Meter')" :aria-label="__('Meter')" :class="inputClass" /></td>
        </tr>
      </table>
      <ul class="space-y-1"><li v-for="c in form.checks" :key="c"><label><input v-model="ticked" type="checkbox" :value="c" /> {{ c }}</label></li></ul>
      <label class="block">{{ __('Signed by') }}<br /><input :aria-label="__('Signed by')" v-model="signedBy" :class="inputClass" data-testid="ho-signed" /></label>
      <SignaturePad v-model="signature" />
      <Button variant="solid" data-testid="ho-complete" :loading="saving" @click="complete">{{ __('Complete handover') }}</Button>
    </template>
  </div>
</template>
<script setup>
import { Button } from 'frappe-ui'
import { onMounted, ref } from 'vue'
import { useRoute } from 'vue-router'
import ErrorLine from '../components/ErrorLine.vue'
import PageHeader from '../components/PageHeader.vue'
import SignaturePad from '../components/SignaturePad.vue'
import { api } from '../lib/api'
import { __ } from '../lib/translate'
import { inputClass } from '../lib/use'

const route = useRoute()
const order = ref(route.query.order || '')
const kind = ref('Check-out')
const form = ref(null)
const rows = ref([])
const ticked = ref([])
const signedBy = ref('')
const signature = ref('')
const error = ref('')
const done = ref('')
const saving = ref(false)
const msg = (e) => e?.messages?.join(' ') || e?.message
async function load(keepDone = false) {
  error.value = ''
  if (keepDone !== true) done.value = ''
  try {
    form.value = await api('handover_form', { order_name: order.value, handover_type: kind.value })
    rows.value = form.value.units.map((u) => ({ ...u, on: true, condition: 'Good', meter_reading: null }))
    ticked.value = []
  } catch (e) {
    form.value = null
    error.value = msg(e)
  }
}
async function complete() {
  error.value = ''
  saving.value = true
  try {
    const res = await api('handover', { order_name: order.value, handover_type: kind.value, units: JSON.stringify(rows.value.filter((u) => u.on).map(({ rental_unit, condition, meter_reading }) => ({ rental_unit, condition, meter_reading }))), checks: JSON.stringify(ticked.value), signed_by: signedBy.value, signature: signature.value })
    done.value = res.name
    await load(true)
  } catch (e) {
    error.value = msg(e)
  } finally {
    saving.value = false
  }
}
onMounted(() => order.value && load())
</script>
