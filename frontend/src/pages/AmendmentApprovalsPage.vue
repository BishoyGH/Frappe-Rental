<template>
  <PageHeader :title="__('Amendment approvals')" />
  <div class="min-w-0 flex-1 overflow-auto px-4 py-3" data-testid="amendment-approvals">
    <div v-if="error" class="mb-3 rounded bg-red-50 p-2.5 text-red-700" data-testid="aa-error">{{ error }}</div>
    <p v-if="loaded && !rows.length" class="text-ink-gray-5" data-testid="aa-empty">{{ __('No amendments waiting for approval.') }}</p>
    <table v-if="rows.length" class="w-full max-w-5xl border-collapse">
      <thead><tr><th v-for="h in ['Contract', 'Requested by', 'Effective', 'Reason', 'Changes', '']" :key="h" :class="th">{{ __(h) }}</th></tr></thead>
      <tbody>
        <tr v-for="r in rows" :key="r.name" data-testid="aa-row">
          <td :class="td"><router-link :to="{ name: 'ContractDetail', params: { name: r.rental_contract } }" class="text-ink-blue-3 hover:underline">{{ r.rental_contract }}</router-link></td>
          <td :class="td">{{ r.requested_by }}</td>
          <td :class="td">{{ fmtDate(r.effective_date) }}</td>
          <td :class="td">{{ r.reason }}</td>
          <td :class="td"><div v-for="(v, k) in parse(r.changes)" :key="k">{{ k }}: <b>{{ v }}</b></div></td>
          <td :class="td">
            <div class="flex items-center gap-2">
              <FormControl v-model="notes[r.name]" type="text" :placeholder="__('Note (needed to reject)')" data-testid="aa-note" />
              <Button size="sm" variant="solid" :label="__('Approve')" data-testid="aa-approve" @click="decide(r, 1)" />
              <Button size="sm" :label="__('Reject')" data-testid="aa-reject" @click="decide(r, 0)" />
            </div>
          </td>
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
import { fmtDate } from '../lib/format'
import { __ } from '../lib/translate'

const th = 'bg-surface-gray-1 px-2.5 py-1.5 text-start text-sm font-medium text-ink-gray-5'
const td = 'border-b px-2.5 py-2 align-top text-ink-gray-7'
const rows = ref([])
const notes = reactive({})
const loaded = ref(false)
const error = ref('')
const errText = (e) => e.messages?.[0] || e.message || __('Something went wrong')
const parse = (s) => { try { return JSON.parse(s || '{}') } catch { return {} } }

async function load() {
  try {
    rows.value = await api('contract_ops.amendment_requests_for', { pending_only: 1 })
    loaded.value = true
  } catch (e) {
    error.value = errText(e)
  }
}
async function decide(r, approve) {
  error.value = ''
  try {
    await api('contract_ops.decide_amendment', { name: r.name, approve, note: notes[r.name] || undefined })
    await load()
  } catch (e) {
    error.value = errText(e)
  }
}
onMounted(load)
</script>
