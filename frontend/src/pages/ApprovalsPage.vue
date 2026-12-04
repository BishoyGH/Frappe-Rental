<template>
  <PageHeader :title="__('Approvals')" />
  <div class="min-w-0 flex-1 overflow-auto px-4 py-3" data-testid="approvals">
    <p class="mb-3 max-w-3xl text-ink-gray-6">
      {{ __('Refunds over {0} and write-offs over {1} need a manager. Ask here, and the manager approves or rejects.', [fmtMoney(limits.Refund), fmtMoney(limits['Write-off'])]) }}
    </p>
    <form class="mb-4 grid max-w-3xl grid-cols-4 items-end gap-3" data-testid="ap-form" @submit.prevent="ask">
      <FormControl v-model="form.kind" type="select" :label="__('What')" :options="kinds" data-testid="ap-kind" />
      <FormControl v-model="form.amount" type="number" :label="__('Amount')" data-testid="ap-amount" />
      <FormControl v-model="form.reference_name" type="text" :label="__('Reference (optional)')" data-testid="ap-ref" />
      <FormControl v-model="form.reason" class="col-span-3" type="text" :label="__('Reason')" data-testid="ap-reason" />
      <Button type="submit" variant="solid" :label="__('Ask for approval')" :disabled="!form.amount || !form.reason" data-testid="ap-ask" />
    </form>
    <div class="mb-3">
      <FormControl v-model="status" type="select" :label="__('Status')" :options="statuses" data-testid="ap-status" @update:model-value="load" />
    </div>
    <div v-if="error" class="mb-3 rounded bg-red-50 p-2.5 text-red-700" data-testid="ap-error">{{ error }}</div>
    <p v-if="loaded && !rows.length" class="text-ink-gray-5" data-testid="ap-empty">{{ __('Nothing here.') }}</p>
    <table v-if="rows.length" class="w-full max-w-5xl border-collapse">
      <thead><tr><th v-for="h in ['What', 'Amount', 'Reason', 'Asked by', '']" :key="h" :class="th">{{ __(h) }}</th></tr></thead>
      <tbody>
        <tr v-for="r in rows" :key="r.name" data-testid="ap-row">
          <td :class="td">{{ __(r.kind) }}<span v-if="r.reference_name" class="text-ink-gray-5"> · {{ r.reference_name }}</span></td>
          <td :class="td">{{ fmtMoney(r.amount) }}</td>
          <td :class="td">{{ r.reason }}<span v-if="r.decision_note" class="text-ink-gray-5"> · {{ r.decision_note }}</span></td>
          <td :class="td">{{ r.requested_by }}</td>
          <td :class="td">
            <div v-if="r.status === 'Pending' && canDecide" class="flex items-center gap-2">
              <FormControl v-model="notes[r.name]" type="text" :placeholder="__('Note')" data-testid="ap-note" />
              <Button size="sm" variant="solid" :label="__('Approve')" data-testid="ap-approve" @click="decide(r, 1)" />
              <Button size="sm" :label="__('Reject')" data-testid="ap-reject" @click="decide(r, 0)" />
            </div>
            <Badge v-else :label="__(r.status)" :theme="{ Approved: 'green', Rejected: 'red', Used: 'gray' }[r.status] || 'orange'" />
          </td>
        </tr>
      </tbody>
    </table>
  </div>
</template>

<script setup>
import { Badge, Button, FormControl } from 'frappe-ui'
import { onMounted, reactive, ref } from 'vue'
import PageHeader from '../components/PageHeader.vue'
import { api } from '../lib/api'
import { fmtMoney } from '../lib/format'
import { __ } from '../lib/translate'

const th = 'bg-surface-gray-1 px-2.5 py-1.5 text-start text-sm font-medium text-ink-gray-5'
const td = 'border-b px-2.5 py-2 text-ink-gray-7'
const status = ref('Pending')
const statuses = ['Pending', 'Approved', 'Rejected', 'Used'].map((v) => ({ label: __(v), value: v }))
const kinds = ['Refund', 'Discount', 'Write-off'].map((v) => ({ label: __(v), value: v }))
const rows = ref([])
const limits = ref({ Refund: 0, 'Write-off': 0 })
const canDecide = ref(false)
const notes = reactive({})
const form = reactive({ kind: 'Refund', amount: '', reference_name: '', reason: '' })
const loaded = ref(false)
const error = ref('')
const errText = (e) => e.messages?.[0] || e.message || __('Something went wrong')

async function load() {
  error.value = ''
  try {
    const out = await api('approvals.approval_list', { status: status.value })
    rows.value = out.rows
    canDecide.value = out.can_decide
    limits.value = out.limits
    loaded.value = true
  } catch (e) {
    error.value = errText(e)
  }
}
async function ask() {
  error.value = ''
  try {
    const ref = form.reference_name.trim()
    await api('approvals.request_approval', {
      kind: form.kind,
      amount: Number(form.amount),
      reason: form.reason,
      reference_doctype: ref && form.kind === 'Refund' ? 'Rental Deposit' : undefined,
      reference_name: ref || undefined,
    })
    form.amount = form.reason = form.reference_name = ''
    status.value = 'Pending'
    await load()
  } catch (e) {
    error.value = errText(e)
  }
}
async function decide(r, approve) {
  error.value = ''
  try {
    await api('approvals.decide_approval', { name: r.name, approve, note: notes[r.name] || undefined })
    await load()
  } catch (e) {
    error.value = errText(e)
  }
}
onMounted(load)
</script>
