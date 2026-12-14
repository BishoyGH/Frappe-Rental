<template>
  <PageHeader :title="__('Inbox')" :hint="__('Approvals and requests that wait for someone.')" />
  <div class="flex-1 space-y-6 overflow-auto p-4 text-sm">
    <ErrorLine :message="error" />
    <section data-testid="inbox-approvals">
      <h2 class="mb-1 font-semibold">{{ __('Approval requests') }}</h2>
      <ul class="divide-y rounded border">
        <li v-for="a in data?.approvals || []" :key="a.name" class="flex items-center gap-3 p-2">
          <span class="flex-1">{{ __(a.kind) }} {{ a.amount }} · {{ a.reason }} <span class="text-ink-gray-5">{{ a.reference_name }}</span></span>
          <Button @click="decide('approval', a.name, 1)">{{ __('Approve') }}</Button>
          <Button theme="red" @click="reject('approval', a.name)">{{ __('Reject') }}</Button>
        </li>
        <li v-if="!(data?.approvals || []).length" class="p-2 text-ink-gray-5">{{ __('Nothing') }}</li>
      </ul>
    </section>
    <section data-testid="inbox-charges">
      <h2 class="mb-1 font-semibold">{{ __('Charges to approve') }}</h2>
      <ul class="divide-y rounded border">
        <li v-for="c in data?.charges || []" :key="c.name" class="flex items-center gap-3 p-2">
          <span class="flex-1">{{ __(c.event_type) }} {{ c.amount }} · {{ c.description }} <router-link :to="{ name: 'Order', params: { name: c.rental_order } }" class="text-ink-blue-3">{{ c.rental_order }}</router-link></span>
          <Button :data-testid="`approve-${c.name}`" @click="decide('charge', c.name, 1)">{{ __('Approve') }}</Button>
          <Button theme="red" @click="decide('charge', c.name, 0)">{{ __('Reject') }}</Button>
        </li>
        <li v-if="!(data?.charges || []).length" class="p-2 text-ink-gray-5">{{ __('Nothing') }}</li>
      </ul>
    </section>
    <section data-testid="inbox-unfilled">
      <h2 class="mb-1 font-semibold">{{ __('Unfilled requests') }}</h2>
      <ul class="divide-y rounded border">
        <li v-for="u in data?.unfilled || []" :key="u.row_key" class="flex items-center gap-3 p-2">
          <router-link :to="{ name: 'Order', params: { name: u.parent } }" class="text-ink-blue-3">{{ u.parent }}</router-link>
          <span>{{ u.kind || u.model }} × {{ u.qty }}</span><StatusBadge :status="u.request_status" />
        </li>
        <li v-if="!(data?.unfilled || []).length" class="p-2 text-ink-gray-5">{{ __('Nothing') }}</li>
      </ul>
    </section>
  </div>
</template>
<script setup>
import { Button } from 'frappe-ui'
import { onMounted, ref } from 'vue'
import ErrorLine from '../components/ErrorLine.vue'
import PageHeader from '../components/PageHeader.vue'
import StatusBadge from '../components/StatusBadge.vue'
import { api } from '../lib/api'
import { __ } from '../lib/translate'
import { useApi } from '../lib/use'

const { data, error, run } = useApi('inbox')
async function decide(kind, name, approve, note) {
  try {
    await api('inbox_decide', { kind, name, approve, note })
    await run()
  } catch (e) {
    error.value = e?.messages?.join(' ') || e?.message
  }
}
function reject(kind, name) {
  const note = window.prompt(__('Say why the request is rejected'))
  if (note) decide(kind, name, 0, note)
}
onMounted(run)
</script>
