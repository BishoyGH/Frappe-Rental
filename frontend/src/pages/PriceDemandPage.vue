<template>
  <PageHeader :title="__('Price vs demand')" />
  <div class="min-w-0 flex-1 overflow-auto px-4 py-3" data-testid="price-demand">
    <div class="mb-3 flex flex-wrap items-end gap-2">
      <FormControl :aria-label="__('From date')" v-model="from" type="date" data-testid="pd-from" />
      <FormControl :aria-label="__('To date')" v-model="to" type="date" data-testid="pd-to" />
      <Button :label="__('Show')" variant="solid" data-testid="pd-show" @click="load" />
    </div>
    <div v-if="error" class="mb-3 rounded bg-red-50 p-2.5 text-red-700" data-testid="pd-error">{{ error }}</div>
    <p v-if="loaded && !rows.length" class="text-ink-gray-5">{{ __('No data for this period') }}</p>
    <div v-if="rows.length" class="rounded border p-3">
      <div class="mb-2 flex gap-4 text-xs text-ink-gray-6">
        <span><span class="mr-1 inline-block h-2 w-4 bg-blue-500 align-middle"></span>{{ __('Occupancy %') }}</span>
        <span><span class="mr-1 inline-block h-0.5 w-4 bg-orange-500 align-middle"></span>{{ __('Average price') }}</span>
      </div>
      <svg :viewBox="`0 0 ${W} ${H}`" class="w-full" role="img" :aria-label="__('Price vs demand')" data-testid="pd-chart">
        <line :x1="L" :y1="H - B" :x2="W - R" :y2="H - B" stroke="currentColor" class="text-gray-300" />
        <rect
          v-for="(r, i) in rows"
          :key="r.date"
          :x="x(i) - bw / 2"
          :y="yOcc(r.occupancy_pct)"
          :width="bw"
          :height="H - B - yOcc(r.occupancy_pct)"
          class="fill-blue-500"
          data-testid="pd-bar"
        >
          <title>{{ r.date }}: {{ r.occupancy_pct }}%</title>
        </rect>
        <polyline v-for="(seg, i) in segments" :key="i" :points="seg" fill="none" stroke="#f97316" stroke-width="2" />
        <text :x="L" :y="H - 6" class="fill-gray-500 text-[10px]">{{ rows[0].date }}</text>
        <text :x="W - R" :y="H - 6" text-anchor="end" class="fill-gray-500 text-[10px]">{{ rows[rows.length - 1].date }}</text>
        <text :x="L - 4" :y="T + 8" text-anchor="end" class="fill-gray-500 text-[10px]">100%</text>
        <text :x="W - R + 4" :y="T + 8" class="fill-gray-500 text-[10px]">{{ maxPrice }}</text>
      </svg>
    </div>
  </div>
</template>

<script setup>
import { Button, FormControl } from 'frappe-ui'
import { computed, onMounted, ref } from 'vue'
import PageHeader from '../components/PageHeader.vue'
import { api } from '../lib/api'
import { __ } from '../lib/translate'

const W = 720, H = 260, L = 36, R = 48, T = 12, B = 22
const iso = (d) => d.toISOString().slice(0, 10)
const today = new Date()
const from = ref(iso(new Date(today.getTime() - 14 * 864e5)))
const to = ref(iso(new Date(today.getTime() + 14 * 864e5)))
const rows = ref([])
const loaded = ref(false)
const error = ref('')

const step = computed(() => (W - L - R) / Math.max(rows.value.length, 1))
const bw = computed(() => Math.max(step.value * 0.7, 2))
const x = (i) => L + step.value * (i + 0.5)
const yOcc = (v) => H - B - ((H - B - T) * Math.min(v, 100)) / 100
const maxPrice = computed(() => Math.max(...rows.value.map((r) => r.avg_price), 1))
const yPrice = (v) => H - B - ((H - B - T) * v) / maxPrice.value
// days with no bookings have no price: break the line there instead of dropping it to zero
const segments = computed(() => {
  const out = []
  let cur = []
  const flush = () => {
    if (cur.length === 1) cur.push(cur[0]) // a single day still draws as a dot
    if (cur.length) out.push(cur.join(' '))
    cur = []
  }
  rows.value.forEach((r, i) => (r.avg_price > 0 ? cur.push(`${x(i)},${yPrice(r.avg_price)}`) : flush()))
  flush()
  return out
})

async function load() {
  error.value = ''
  try {
    rows.value = await api('analytics.price_vs_demand', { from_date: from.value, to_date: to.value })
    loaded.value = true
  } catch (e) {
    error.value = e.message
  }
}
onMounted(load)
</script>
