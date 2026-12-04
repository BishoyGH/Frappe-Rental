<template>
  <PageHeader :title="__('Document verification')" />
  <div class="min-w-0 flex-1 overflow-auto px-4 py-3" data-testid="doc-queue">
    <div class="mb-3">
      <FormControl v-model="status" type="select" :label="__('Status')" :options="statuses" data-testid="dq-status" @update:model-value="load" />
    </div>
    <div v-if="error" class="mb-3 rounded bg-red-50 p-2.5 text-red-700" data-testid="dq-error">{{ error }}</div>
    <p v-if="loaded && !rows.length" class="text-ink-gray-5" data-testid="dq-empty">{{ __('Nothing to review.') }}</p>
    <table v-if="rows.length" class="w-full max-w-5xl border-collapse">
      <thead><tr><th v-for="h in ['Customer', 'Document', 'Uploaded', 'Expires on', '']" :key="h" :class="th">{{ __(h) }}</th></tr></thead>
      <tbody>
        <tr v-for="r in rows" :key="r.name" data-testid="dq-row">
          <td :class="td">{{ r.customer }}</td>
          <td :class="td"><a v-if="r.file" :href="r.file" target="_blank" class="text-ink-blue-3 hover:underline">{{ __(r.document_type) }}</a><span v-else>{{ __(r.document_type) }}</span></td>
          <td :class="td">{{ fmtDate(r.creation, true) }}</td>
          <td :class="td">{{ r.expires_on ? fmtDate(r.expires_on) : '-' }}</td>
          <td :class="td">
            <div v-if="r.status === 'Pending'" class="flex items-center gap-2">
              <Button size="sm" variant="solid" :label="__('Verify')" data-testid="dq-verify" @click="decide(r, true)" />
              <FormControl v-model="notes[r.name]" type="text" :placeholder="__('Reason to reject')" data-testid="dq-note" />
              <Button size="sm" theme="red" :label="__('Reject')" data-testid="dq-reject" @click="decide(r, false)" />
            </div>
            <Badge v-else :label="__(r.status)" :theme="r.status === 'Verified' ? 'green' : 'red'" />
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
import { fmtDate } from '../lib/format'
import { __ } from '../lib/translate'

const th = 'bg-surface-gray-1 px-2.5 py-1.5 text-start text-sm font-medium text-ink-gray-5'
const td = 'border-b px-2.5 py-2 text-ink-gray-7'
const status = ref('Pending')
const statuses = ['Pending', 'Verified', 'Rejected'].map((v) => ({ label: __(v), value: v }))
const rows = ref([])
const notes = reactive({})
const loaded = ref(false)
const error = ref('')
const errText = (e) => e.messages?.[0] || e.message || __('Something went wrong')

async function load() {
  error.value = ''
  try {
    rows.value = await api('customer_documents.verification_queue', { status: status.value })
    loaded.value = true
  } catch (e) {
    error.value = errText(e)
  }
}
async function decide(r, approved) {
  error.value = ''
  try {
    await api('customer_documents.verify_document', { name: r.name, approved, note: notes[r.name] || undefined })
    await load()
  } catch (e) {
    error.value = errText(e)
  }
}
onMounted(load)
</script>
