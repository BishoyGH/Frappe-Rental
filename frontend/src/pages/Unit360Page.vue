<template>
  <PageHeader :title="data?.unit?.unit_name || name" :parent="{ label: __('Units'), to: { name: 'Units' } }" />
  <div class="min-w-0 flex-1 overflow-auto px-4 py-3" data-testid="unit-360">
    <div v-if="error" class="mb-3 rounded bg-red-50 p-2.5 text-red-700" data-testid="u360-error">{{ error }}</div>
    <template v-if="data">
      <div class="mb-4 flex flex-wrap items-center gap-6 rounded border p-3">
        <div>
          <div class="text-sm text-ink-gray-5">{{ __('Item') }}</div>
          <div>{{ data.unit.rental_item }}</div>
        </div>
        <div>
          <div class="text-sm text-ink-gray-5">{{ __('Status') }}</div>
          <div data-testid="u360-status">{{ data.unit.status }}</div>
        </div>
        <div>
          <div class="text-sm text-ink-gray-5">{{ __('Location') }}</div>
          <div>{{ data.unit.location || '–' }}</div>
        </div>
        <div>
          <div class="text-sm text-ink-gray-5">{{ __('Utilisation, last {0} days', [data.utilisation.days]) }}</div>
          <div class="text-lg font-semibold" data-testid="u360-util">{{ data.utilisation.percent }}%</div>
          <div class="text-sm text-ink-gray-5">{{ data.utilisation.busy_hours }} {{ __('busy hours') }}</div>
        </div>
      </div>
      <div class="grid gap-4 md:grid-cols-3">
        <section data-testid="u360-bookings">
          <h2 class="mb-1 font-semibold">{{ __('Bookings') }}</h2>
          <p v-if="!data.bookings.length" class="text-ink-gray-5">{{ __('None') }}</p>
          <router-link v-for="b in data.bookings" :key="b.name" :to="{ name: 'BookingDetail', params: { name: b.name } }" class="mb-1.5 block rounded border p-2" data-testid="u360-booking">
            <div class="flex justify-between"><span>{{ b.name }}</span><StatusBadge :status="b.status" /></div>
            <div class="text-sm text-ink-gray-5">{{ b.customer }} · {{ fmtDate(b.from_datetime, true) }}</div>
          </router-link>
        </section>
        <section data-testid="u360-blocks">
          <h2 class="mb-1 font-semibold">{{ __('Blocks and maintenance') }}</h2>
          <p v-if="!data.blocks.length" class="text-ink-gray-5">{{ __('None') }}</p>
          <div v-for="k in data.blocks" :key="k.name" class="mb-1.5 rounded border p-2">
            <div>{{ k.reason || k.name }}</div>
            <div class="text-sm text-ink-gray-5">{{ fmtDate(k.from_datetime, true) }} → {{ fmtDate(k.to_datetime, true) }}</div>
          </div>
        </section>
        <section data-testid="u360-tasks">
          <h2 class="mb-1 font-semibold">{{ __('Housekeeping') }}</h2>
          <p v-if="!data.housekeeping.length" class="text-ink-gray-5">{{ __('None') }}</p>
          <div v-for="t in data.housekeeping" :key="t.name" class="mb-1.5 rounded border p-2">
            <div class="flex justify-between"><span>{{ t.task_type }}</span><span class="text-sm text-ink-gray-5">{{ t.status }}</span></div>
            <div v-if="t.due_by" class="text-sm text-ink-gray-5">{{ fmtDate(t.due_by, true) }}</div>
          </div>
        </section>
      </div>
    </template>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import PageHeader from '../components/PageHeader.vue'
import StatusBadge from '../components/StatusBadge.vue'
import { api } from '../lib/api'
import { fmtDate } from '../lib/format'
import { __ } from '../lib/translate'

const props = defineProps({ name: String })
const data = ref(null)
const error = ref('')
onMounted(async () => {
  try {
    data.value = await api('staff_views.unit_360', { unit: props.name })
  } catch (e) {
    error.value = e.message
  }
})
</script>
