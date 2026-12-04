<template>
  <PageHeader :title="__('Today on the go')" />
  <div class="min-w-0 flex-1 overflow-auto px-3 py-3" data-testid="mobile-today">
    <p class="mb-3 text-sm text-ink-gray-5">{{ __('Swipe right to start the handover, swipe left to open the booking.') }}</p>
    <div v-if="error" class="mb-3 rounded bg-red-50 p-2.5 text-red-700" data-testid="mt-error">{{ error }}</div>
    <section v-for="col in columns" :key="col.key" class="mb-4" :data-testid="`mt-${col.key}`">
      <h2 class="mb-2 font-semibold">{{ col.label }} <span class="text-ink-gray-5" data-testid="mt-count">{{ (board[col.key] || []).length }}</span></h2>
      <p v-if="loaded && !(board[col.key] || []).length" class="text-ink-gray-5">{{ __('Nothing here') }}</p>
      <SwipeRow
        v-for="b in board[col.key] || []" :key="b.name" class="mb-2"
        :right-label="col.action" :left-label="__('Open')"
        @right="router.push({ name: 'Handovers', query: { booking: b.name } })"
        @left="router.push({ name: 'BookingDetail', params: { name: b.name } })"
      >
        <div class="flex items-center justify-between"><span class="font-medium">{{ b.name }}</span><StatusBadge :status="b.status" /></div>
        <div class="text-ink-gray-6">{{ b.customer }}</div>
        <div class="text-sm text-ink-gray-5">{{ fmtDate(b.from_datetime, true) }} → {{ fmtDate(b.to_datetime, true) }}</div>
        <div class="mt-2 flex gap-2">
          <Button size="sm" :label="col.action" data-testid="mt-act" @click.stop="router.push({ name: 'Handovers', query: { booking: b.name } })" />
        </div>
      </SwipeRow>
    </section>
  </div>
</template>

<script setup>
import { Button } from 'frappe-ui'
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import PageHeader from '../components/PageHeader.vue'
import StatusBadge from '../components/StatusBadge.vue'
import SwipeRow from '../components/SwipeRow.vue'
import { api } from '../lib/api'
import { fmtDate } from '../lib/format'
import { __ } from '../lib/translate'

const router = useRouter()
const columns = [
  { key: 'arrivals', label: __('Arriving today'), action: __('Hand out') },
  { key: 'departures', label: __('Departing today'), action: __('Take back') },
  { key: 'in_house', label: __('In house'), action: __('Take back') },
]
const board = ref({})
const loaded = ref(false)
const error = ref('')
onMounted(async () => {
  try {
    board.value = await api('staff_views.today_board')
  } catch (e) {
    error.value = e.messages?.[0] || e.message
  }
  loaded.value = true
})
</script>
