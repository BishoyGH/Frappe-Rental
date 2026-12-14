<template>
  <PageHeader :title="__('Today')" :hint="__('What starts, ends and is late today, and requests still waiting for a unit.')" />
  <div class="flex-1 space-y-6 overflow-auto p-4">
    <ErrorLine :message="error" />
    <section v-for="b in blocks" :key="b.key" :data-testid="`today-${b.key}`">
      <h2 class="mb-1 text-sm font-semibold">{{ b.title }} <span class="text-ink-gray-5">({{ (data?.[b.key] || []).length }})</span></h2>
      <OrderTable v-if="b.key !== 'unfilled'" :rows="data?.[b.key] || []" :empty="__('Nothing')" />
      <ul v-else class="divide-y rounded border text-sm">
        <li v-for="u in data?.unfilled || []" :key="u.row_key" class="flex gap-3 p-2">
          <router-link :to="{ name: 'Order', params: { name: u.parent } }" class="text-ink-blue-3">{{ u.parent }}</router-link>
          <span>{{ u.kind || u.model }} × {{ u.qty }}</span><span class="text-ink-gray-5">{{ fmtDate(u.from_datetime) }}</span><StatusBadge :status="u.request_status" />
        </li>
        <li v-if="!(data?.unfilled || []).length" class="p-2 text-ink-gray-5">{{ __('Nothing') }}</li>
      </ul>
    </section>
  </div>
</template>
<script setup>
import { onMounted } from 'vue'
import ErrorLine from '../components/ErrorLine.vue'
import OrderTable from '../components/OrderTable.vue'
import PageHeader from '../components/PageHeader.vue'
import StatusBadge from '../components/StatusBadge.vue'
import { fmtDate } from '../lib/format'
import { __ } from '../lib/translate'
import { useApi } from '../lib/use'

const { data, error, run } = useApi('today')
const blocks = [
  { key: 'starting', title: __('Starting today') },
  { key: 'ending', title: __('Ending today') },
  { key: 'overdue', title: __('Overdue returns') },
  { key: 'running', title: __('Running') },
  { key: 'unfilled', title: __('Unfilled requests') },
]
onMounted(run)
</script>
