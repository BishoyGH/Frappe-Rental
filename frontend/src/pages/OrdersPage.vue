<template>
  <PageHeader :title="__('Orders')">
    <router-link :to="{ name: 'Book' }"><Button variant="solid" data-testid="new-booking">{{ __('New booking') }}</Button></router-link>
  </PageHeader>
  <div class="flex-1 space-y-3 overflow-auto p-4">
    <div class="flex gap-2">
      <input v-model="q" type="search" :placeholder="__('Search')" :aria-label="__('Search')" :class="inputClass" data-testid="orders-search" @input="load" />
      <select v-model="status" :class="inputClass" :aria-label="__('Status')" data-testid="orders-status" @change="load">
        <option value="">{{ __('All') }}</option><option v-for="s in statuses" :key="s" :value="s">{{ __(s) }}</option>
      </select>
    </div>
    <ErrorLine :message="error" />
    <OrderTable :rows="data || []" />
  </div>
</template>
<script setup>
import { Button } from 'frappe-ui'
import { onMounted, ref } from 'vue'
import ErrorLine from '../components/ErrorLine.vue'
import OrderTable from '../components/OrderTable.vue'
import PageHeader from '../components/PageHeader.vue'
import { __ } from '../lib/translate'
import { inputClass, useApi } from '../lib/use'

const statuses = ['Draft', 'Hold', 'Confirmed', 'Active', 'Completed', 'Cancelled']
const q = ref('')
const status = ref('')
const { data, error, run } = useApi('orders', [])
const load = () => run({ q: q.value, status: status.value })
onMounted(load)
</script>
