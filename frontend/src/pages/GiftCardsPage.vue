<template>
  <PageHeader :title="__('Gift cards')">
    <Button variant="solid" :label="__('Issue gift card')" data-testid="gc-new" @click="creating = !creating" />
  </PageHeader>
  <div class="min-w-0 flex-1 overflow-auto px-4 py-3" data-testid="gift-cards">
    <div v-if="issued" class="mb-3 rounded bg-green-50 p-2.5 text-green-800" data-testid="gc-issued">
      {{ __('Gift card issued. Code:') }} <b class="font-mono">{{ issued }}</b>
    </div>
    <div v-if="creating" class="mb-4 max-w-2xl rounded border p-3" data-testid="gc-form">
      <div class="grid gap-3 md:grid-cols-2">
        <FormControl v-model="form.amount" type="number" :label="__('Amount')" data-testid="gc-amount" />
        <FormControl v-model="form.expires_on" type="date" :label="__('Expires on')" data-testid="gc-expires" />
        <LinkPicker v-model="form.purchaser" doctype="Customer" :placeholder="__('Purchaser (optional)')" data-testid="gc-purchaser" />
        <FormControl v-model="form.recipient_email" type="text" :label="__('Recipient email')" data-testid="gc-email" />
      </div>
      <FormControl v-model="form.message" type="text" class="mt-3" :label="__('Message')" data-testid="gc-message" />
      <div class="mt-3 flex gap-2">
        <Button variant="solid" :label="__('Issue')" :loading="busy" data-testid="gc-issue" @click="issue" />
        <Button :label="__('Cancel')" @click="creating = false" />
      </div>
    </div>
    <div class="mb-3">
      <FormControl v-model="status" type="select" :options="statusOptions" :label="__('Status')" data-testid="gc-status" @update:model-value="load" />
    </div>
    <div v-if="error" class="mb-3 rounded bg-red-50 p-2.5 text-red-700" data-testid="gc-error">{{ error }}</div>
    <p v-if="loaded && !rows.length" class="text-ink-gray-5" data-testid="gc-empty">{{ __('No gift cards yet.') }}</p>
    <table v-if="rows.length" class="w-full text-left text-sm">
      <thead>
        <tr class="border-b text-ink-gray-5">
          <th class="py-1.5 pr-3">{{ __('Code') }}</th>
          <th class="pr-3 text-end">{{ __('Amount') }}</th>
          <th class="pr-3">{{ __('Status') }}</th>
          <th class="pr-3">{{ __('Expires on') }}</th>
          <th class="pr-3">{{ __('Purchaser') }}</th>
          <th class="pr-3">{{ __('Redeemed by') }}</th>
          <th></th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="r in visible" :key="r.name" class="border-b" data-testid="gc-row">
          <td class="py-1.5 pr-3 font-mono">{{ r.code }}</td>
          <td class="pr-3 text-end">{{ fmtMoney(r.amount) }}</td>
          <td class="pr-3"><Badge :label="__(r.status)" :theme="theme(r.status)" /></td>
          <td class="pr-3">{{ r.expires_on ? fmtDate(r.expires_on) : '-' }}</td>
          <td class="pr-3">{{ r.purchaser || '-' }}</td>
          <td class="pr-3">{{ r.redeemed_by || '-' }}</td>
          <td><Button v-if="r.status === 'Active'" size="sm" :label="__('Cancel card')" data-testid="gc-cancel" @click="cancel(r)" /></td>
        </tr>
      </tbody>
    </table>
  </div>
</template>

<script setup>
import { Badge, Button, FormControl } from 'frappe-ui'
import { computed, onMounted, reactive, ref } from 'vue'
import LinkPicker from '../components/LinkPicker.vue'
import PageHeader from '../components/PageHeader.vue'
import { api } from '../lib/api'
import { fmtDate, fmtMoney } from '../lib/format'
import { undoable } from '../lib/undo'
import { __ } from '../lib/translate'

const rows = ref([])
const hidden = ref([]) // rows waiting for their Undo window to pass (F103)
const visible = computed(() => rows.value.filter((r) => !hidden.value.includes(r.code)))
const loaded = ref(false)
const error = ref('')
const busy = ref(false)
const creating = ref(false)
const issued = ref('')
const status = ref('')
const form = reactive({ amount: '', expires_on: '', purchaser: '', recipient_email: '', message: '' })
const statusOptions = ['', 'Active', 'Redeemed', 'Expired', 'Cancelled'].map((v) => ({ label: v ? __(v) : __('All'), value: v }))
const theme = (s) => ({ Active: 'green', Redeemed: 'blue', Expired: 'orange', Cancelled: 'red' })[s] || 'gray'
const errText = (e) => e.messages?.[0] || e.message || __('Something went wrong')

async function load() {
  try {
    rows.value = await api('gift_card.listing', { status: status.value || undefined })
  } catch (e) {
    error.value = errText(e)
  }
  loaded.value = true
}
async function issue() {
  busy.value = true
  error.value = ''
  try {
    const out = await api('gift_card.issue_card', {
      amount: form.amount,
      purchaser: form.purchaser || undefined,
      recipient_email: form.recipient_email || undefined,
      expires_on: form.expires_on || undefined,
      message: form.message || undefined,
    })
    issued.value = out.code
    creating.value = false
    await load()
  } catch (e) {
    error.value = errText(e)
  } finally {
    busy.value = false
  }
}
function cancel(r) {
  error.value = ''
  hidden.value = [...hidden.value, r.code]
  undoable(
    __('Gift card cancelled'),
    async () => {
      try {
        await api('gift_card.cancel_card', { code: r.code })
      } catch (e) {
        error.value = errText(e)
      }
      hidden.value = hidden.value.filter((c) => c !== r.code)
      await load()
    },
    { onUndo: () => (hidden.value = hidden.value.filter((c) => c !== r.code)) },
  )
}
onMounted(load)
</script>
