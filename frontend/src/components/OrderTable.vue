<template>
  <table class="w-full text-sm" data-testid="order-table">
    <thead class="text-start text-ink-gray-5">
      <tr><th class="p-2 text-start">{{ __('Order') }}</th><th class="p-2 text-start">{{ __('Customer') }}</th><th class="p-2 text-start">{{ __('Type') }}</th><th class="p-2 text-start">{{ __('From') }}</th><th class="p-2 text-start">{{ __('To') }}</th><th class="p-2 text-start">{{ __('Status') }}</th></tr>
    </thead>
    <tbody>
      <tr v-for="o in rows" :key="o.name" class="border-t hover:bg-surface-gray-1">
        <td class="p-2"><router-link :to="{ name: 'Order', params: { name: o.name } }" class="text-ink-blue-3 hover:underline">{{ o.name }}</router-link></td>
        <td class="p-2">{{ o.customer_name || o.customer }}</td>
        <td class="p-2">{{ o.rental_type }}</td>
        <td class="p-2">{{ fmtDate(o.start_datetime, true) }}</td>
        <td class="p-2">{{ fmtDate(o.end_datetime, true) }}</td>
        <td class="p-2"><StatusBadge :status="o.status" /></td>
      </tr>
      <tr v-if="!rows.length"><td colspan="6" class="p-4 text-center text-ink-gray-5">{{ empty || __('Nothing here') }}</td></tr>
    </tbody>
  </table>
</template>
<script setup>
import StatusBadge from './StatusBadge.vue'
import { fmtDate } from '../lib/format'
defineProps({ rows: { type: Array, default: () => [] }, empty: String })
</script>
