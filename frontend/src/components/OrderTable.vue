<template>
  <div class="overflow-hidden rounded-lg border" data-testid="order-table">
    <table class="w-full text-base">
      <thead class="bg-surface-gray-2 text-sm text-ink-gray-6">
        <tr><th v-for="h in heads" :key="h" class="px-3 py-2 text-start font-medium">{{ h }}</th></tr>
      </thead>
      <tbody class="divide-y">
        <tr v-for="o in rows" :key="o.name" class="hover:bg-surface-gray-1">
          <td class="px-3 py-2"><router-link :to="{ name: 'Order', params: { name: o.name } }" class="font-medium text-ink-gray-9 hover:underline">{{ o.name }}</router-link></td>
          <td class="px-3 py-2">{{ o.customer_name || o.customer }}</td>
          <td class="px-3 py-2 text-ink-gray-6">{{ o.rental_type }}</td>
          <td class="px-3 py-2 text-ink-gray-6">{{ fmtDate(o.start_datetime, true) }}</td>
          <td class="px-3 py-2 text-ink-gray-6">{{ fmtDate(o.end_datetime, true) }}</td>
          <td class="px-3 py-2"><StatusBadge :status="o.status" /></td>
        </tr>
        <tr v-if="!rows.length"><td colspan="6" class="p-6 text-center text-ink-gray-5">{{ empty || __('Nothing here') }}</td></tr>
      </tbody>
    </table>
  </div>
</template>
<script setup>
import StatusBadge from './StatusBadge.vue'
import { fmtDate } from '../lib/format'
import { __ } from '../lib/translate'
defineProps({ rows: { type: Array, default: () => [] }, empty: String })
const heads = [__('Order'), __('Customer'), __('Type'), __('From'), __('To'), __('Status')]
</script>
