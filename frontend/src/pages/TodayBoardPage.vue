<template>
  <PageHeader :title="__('Today board')" />
  <div class="min-w-0 flex-1 overflow-auto px-4 py-3" data-testid="today-board">
    <div v-if="error" class="mb-3 rounded bg-red-50 p-2.5 text-red-700" data-testid="tb-error">{{ error }}</div>
    <router-link
      v-if="board.unbilled_hours"
      :to="{ name: 'TimeEntry', query: { tab: 'unbilled' } }"
      class="mb-3 block rounded bg-orange-50 p-2.5 text-orange-800 hover:underline"
      data-testid="tb-unbilled"
    >
      {{ __('{0} timesheets with hours that were never billed. Fix them.').replace('{0}', board.unbilled_hours) }}
    </router-link>
    <div class="grid gap-3 md:grid-cols-3">
      <section v-for="col in columns" :key="col.key" class="rounded border bg-surface-gray-1 p-2" :data-testid="`tb-${col.key}`">
        <h2 class="mb-2 flex items-center justify-between font-semibold">
          {{ col.label }}
          <span class="rounded bg-surface-white px-1.5 text-sm text-ink-gray-6" data-testid="tb-count">{{ (board[col.key] || []).length }}</span>
        </h2>
        <p v-if="loaded && !(board[col.key] || []).length" class="px-1 py-2 text-ink-gray-5">{{ __('Nothing here') }}</p>
        <router-link
          v-for="b in board[col.key] || []"
          :key="b.name"
          :to="{ name: 'BookingDetail', params: { name: b.name } }"
          class="mb-2 block rounded border bg-surface-white p-2 hover:border-outline-gray-3"
          data-testid="tb-card"
        >
          <div class="flex items-center justify-between">
            <span class="font-medium">{{ b.name }}</span>
            <StatusBadge :status="b.status" />
          </div>
          <div class="text-ink-gray-6">{{ b.customer }}</div>
          <div class="text-sm text-ink-gray-5">{{ fmtDate(b.from_datetime, true) }} → {{ fmtDate(b.to_datetime, true) }}</div>
        </router-link>
      </section>
    </div>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import PageHeader from '../components/PageHeader.vue'
import StatusBadge from '../components/StatusBadge.vue'
import { api } from '../lib/api'
import { fmtDate } from '../lib/format'
import { __ } from '../lib/translate'

const columns = [
  { key: 'arrivals', label: __('Arriving today') },
  { key: 'in_house', label: __('In house') },
  { key: 'departures', label: __('Departing today') },
]
const board = ref({})
const loaded = ref(false)
const error = ref('')
onMounted(async () => {
  try {
    board.value = await api('staff_views.today_board')
  } catch (e) {
    error.value = e.message
  }
  loaded.value = true
})
</script>
