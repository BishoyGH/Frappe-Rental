<template>
  <PageHeader :title="__('Orders')">
    <router-link :to="{ name: 'Book' }"><Button variant="solid" data-testid="new-booking">{{ __('New booking') }}</Button></router-link>
  </PageHeader>
  <div class="flex-1 space-y-3 overflow-auto p-4">
    <div class="flex gap-2">
      <FormControl v-model="q" type="search" :placeholder="__('Search')" :aria-label="__('Search')" data-testid="orders-search" @input="load" />
      <FormControl v-model="status" type="select" :options="statusOptions" :aria-label="__('Status')" data-testid="orders-status" @change="load" />
    </div>
    <ErrorLine :message="error" />
    <OrderTable :rows="data || []" />
  </div>
</template>
<script setup>
import { Button, FormControl } from 'frappe-ui'
import { onMounted, ref } from 'vue'
import ErrorLine from '../components/ErrorLine.vue'
import OrderTable from '../components/OrderTable.vue'
import PageHeader from '../components/PageHeader.vue'
import { __ } from '../lib/translate'
import { useApi } from '../lib/use'

const statuses = ['Draft', 'Hold', 'Confirmed', 'Active', 'Completed', 'Cancelled']
const statusOptions = [{ label: __('All'), value: '' }, ...statuses.map((s) => ({ label: __(s), value: s }))]
const q = ref('')
const status = ref('')
const { data, error, run } = useApi('orders', [])
const load = () => run({ q: q.value, status: status.value })
onMounted(load)
</script>
