<template>
  <PageHeader :title="name" :parent="{ label: __('Orders'), href: '/app/rental-order' }">
    <template #title-extra><StatusBadge v-if="doc" :status="doc.status" /></template>
    <template v-if="doc">
      <Button v-if="doc.status === 'Draft'" data-testid="act-hold" @click="act('hold')">{{ __('Hold') }}</Button>
      <Button v-if="['Draft', 'Hold'].includes(doc.status)" variant="solid" data-testid="act-confirm" @click="confirmOrder">{{ __('Confirm') }}</Button>
      <Button v-if="!doc.is_signed && !['Completed', 'Cancelled'].includes(doc.status)" data-testid="act-sign" @click="act('sign')">{{ __('Sign') }}</Button>
      <router-link v-if="['Confirmed', 'Active'].includes(doc.status)" :to="{ name: 'Handover', query: { order: name } }"><Button data-testid="act-handover">{{ __('Handover') }}</Button></router-link>
      <Button v-if="doc.status === 'Active'" data-testid="act-complete" @click="act('complete')">{{ __('Complete') }}</Button>
      <Button v-if="!['Completed', 'Cancelled'].includes(doc.status)" theme="red" data-testid="act-cancel" @click="cancelOrder">{{ __('Cancel order') }}</Button>
    </template>
  </PageHeader>
  <div v-if="doc" class="flex-1 space-y-5 overflow-auto p-4 text-sm">
    <ErrorLine :message="error" />
    <p v-if="note" class="rounded bg-surface-gray-2 px-3 py-2" data-testid="order-note">{{ note }}</p>
    <dl class="grid grid-cols-2 gap-2 sm:grid-cols-4">
      <div v-for="f in facts" :key="f[0]"><dt class="text-ink-gray-5">{{ f[0] }}</dt><dd class="font-medium">{{ f[1] }}</dd></div>
    </dl>
    <section>
      <h2 class="mb-1 font-semibold">{{ __('Lines') }}</h2>
      <table class="w-full">
        <tr v-for="l in doc.lines" :key="l.row_key" class="border-t">
          <td class="p-2">{{ l.rental_item || l.kind || l.model }}</td><td class="p-2">{{ l.rental_unit }}</td>
          <td class="p-2"><StatusBadge v-if="l.request_status" :status="l.request_status" /></td><td class="p-2 text-end">{{ l.amount }}</td>
        </tr>
      </table>
    </section>
    <section>
      <h2 class="mb-1 font-semibold">{{ __('Handovers') }}</h2>
      <ul class="divide-y rounded border"><li v-for="h in doc.handovers" :key="h.name" class="flex gap-3 p-2">{{ h.name }} {{ __(h.handover_type) }} <StatusBadge :status="h.status" /></li>
        <li v-if="!doc.handovers.length" class="p-2 text-ink-gray-5">{{ __('Nothing') }}</li></ul>
    </section>
  </div>
  <ErrorLine v-else :message="error" />
</template>
<script setup>
import { Button } from 'frappe-ui'
import { computed, onMounted, ref } from 'vue'
import ErrorLine from '../components/ErrorLine.vue'
import PageHeader from '../components/PageHeader.vue'
import StatusBadge from '../components/StatusBadge.vue'
import { docCall } from '../lib/api'
import { fmtDate } from '../lib/format'
import { __ } from '../lib/translate'

const props = defineProps({ name: String })
const doc = ref(null)
const error = ref('')
const note = ref('')
const facts = computed(() => [
  [__('Customer'), doc.value.customer_name],
  [__('Type'), doc.value.rental_type],
  [__('From'), fmtDate(doc.value.start_datetime, true)],
  [__('To'), fmtDate(doc.value.end_datetime, true)],
  [__('Total'), doc.value.grand_total],
  [__('Invoiced'), doc.value.invoiced_amount],
  [__('Paid'), doc.value.paid_amount],
  [__('Deposit'), doc.value.deposit_required],
])
async function load() {
  try {
    doc.value = await docCall('Rental Order', props.name, 'detail')
  } catch (e) {
    error.value = e?.messages?.join(' ') || e?.message
  }
}
async function act(action) {
  error.value = ''
  try {
    await docCall('Rental Order', props.name, action === 'cancel' ? 'cancel_order' : action)
    await load()
  } catch (e) {
    error.value = e?.messages?.join(' ') || e?.message
  }
}
async function confirmOrder() {
  // A contract type needs the customer's signature first: offer to record it, then confirm in one go.
  if (doc.value.requires_contract && !doc.value.is_signed) {
    if (!window.confirm(__('This order needs the customer\'s signature. Record it now and confirm?'))) return
    await act('sign')
    if (error.value) return
  }
  await act('confirm')
}
async function cancelOrder() {
  try {
    const p = await docCall('Rental Order', props.name, 'cancellation_preview')
    if (p && typeof p === 'object') note.value = `${__('Cancelling')}: ${p.refund ?? ''} ${p.fee ?? ''}`.trim()
    if (!window.confirm(__('Cancel this order?'))) return
  } catch (e) {
    /* a preview is optional */
  }
  await act('cancel')
}
onMounted(load)
</script>
