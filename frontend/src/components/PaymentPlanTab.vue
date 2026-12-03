<template>
  <div data-testid="plan-tab">
    <div v-if="error" class="mb-3 rounded bg-red-50 p-2.5 text-red-700" data-testid="plan-error">{{ error }}</div>
    <template v-if="plan">
      <p class="mb-2 text-ink-gray-6">
        {{ __('Total') }} {{ fmtMoney(plan.total) }} · {{ __('Paid') }} {{ fmtMoney(plan.paid) }} · {{ __('Balance') }} {{ fmtMoney(plan.balance) }}
        <Badge class="ms-2" :label="__(plan.status)" :theme="plan.status === 'Completed' ? 'green' : 'blue'" />
      </p>
      <table class="w-full max-w-2xl text-left text-sm" data-testid="plan-rows">
        <thead>
          <tr class="border-b text-ink-gray-5">
            <th class="py-1.5 pr-3">#</th>
            <th class="pr-3">{{ __('Due') }}</th>
            <th class="pr-3 text-end">{{ __('Amount') }}</th>
            <th class="pr-3">{{ __('Status') }}</th>
            <th></th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="i in plan.instalments" :key="i.idx" class="border-b" data-testid="plan-row">
            <td class="py-1.5 pr-3">{{ i.idx }}</td>
            <td class="pr-3">{{ fmtDate(i.due_date) }}</td>
            <td class="pr-3 text-end">{{ fmtMoney(i.amount) }}</td>
            <td class="pr-3"><Badge :label="__(i.status)" :theme="{ Paid: 'green', Overdue: 'red' }[i.status] || 'gray'" /></td>
            <td><Button v-if="i.status !== 'Paid' && plan.status === 'Active'" size="sm" :label="__('Mark paid')" data-testid="plan-paid" @click="markPaid(i)" /></td>
          </tr>
        </tbody>
      </table>
      <Button v-if="plan.status === 'Active'" class="mt-3" :label="__('Cancel plan')" data-testid="plan-cancel" @click="cancel" />
    </template>
    <div v-else data-testid="plan-form">
      <p class="mb-3 text-ink-gray-6">{{ __('Split the amount into instalments the customer pays over time.') }}</p>
      <div class="flex flex-wrap items-end gap-2">
        <FormControl v-model="form.count" type="number" :label="__('Instalments')" class="w-28" data-testid="plan-count" />
        <FormControl v-model="form.first_due" type="date" :label="__('First due')" data-testid="plan-first" />
        <FormControl v-model="form.every" type="select" :options="everyOptions" :label="__('Every')" data-testid="plan-every" />
        <Button variant="solid" :label="__('Create plan')" :loading="busy" data-testid="plan-create" @click="create" />
      </div>
    </div>
  </div>
</template>

<script setup>
import { Badge, Button, FormControl } from 'frappe-ui'
import { onMounted, reactive, ref } from 'vue'
import { api } from '../lib/api'
import { fmtDate, fmtMoney } from '../lib/format'
import { __ } from '../lib/translate'

const props = defineProps({ name: { type: String, required: true } })
const plan = ref(null)
const error = ref('')
const busy = ref(false)
const form = reactive({ count: 3, first_due: '', every: 'Month' })
const everyOptions = ['Week', 'Month'].map((v) => ({ label: __(v), value: v }))
const errText = (e) => e.messages?.[0] || e.message || __('Something went wrong')

async function load() {
  try {
    plan.value = await api('payment_plan.for_booking', { booking: props.name })
  } catch (e) {
    error.value = errText(e)
  }
}
async function run(fn) {
  busy.value = true
  error.value = ''
  try {
    await fn()
    await load()
  } catch (e) {
    error.value = errText(e)
  } finally {
    busy.value = false
  }
}
const create = () => run(() => api('payment_plan.create_plan', { booking: props.name, count: form.count, first_due: form.first_due, every: form.every }))
const markPaid = (i) => run(() => api('payment_plan.mark_instalment_paid', { plan: plan.value.name, idx: i.idx }))
const cancel = () => run(() => api('payment_plan.cancel_plan', { plan: plan.value.name }))
onMounted(load)
</script>
