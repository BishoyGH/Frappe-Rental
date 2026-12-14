<template>
  <PageHeader :title="__('Visits')" :hint="__('Service visits, rounds and shifts linked to an order.')" />
  <div class="flex-1 overflow-auto p-4 text-sm">
    <ErrorLine :message="error" />
    <table class="w-full" data-testid="visit-table">
      <tr v-for="v in data || []" :key="v.name" class="border-t">
        <td class="p-2"><a :href="`/app/task/${v.name}`" class="text-ink-blue-3">{{ v.subject }}</a></td><td class="p-2">{{ v.visit_kind }}</td>
        <td class="p-2">{{ v.rental_unit }}</td><td class="p-2">{{ fmtDate(v.exp_start_date) }}</td><td class="p-2">{{ v.status }}</td>
      </tr>
      <tr v-if="!(data || []).length"><td class="p-4 text-center text-ink-gray-5">{{ __('Nothing here') }}</td></tr>
    </table>
  </div>
</template>
<script setup>
import { onMounted } from 'vue'
import ErrorLine from '../components/ErrorLine.vue'
import PageHeader from '../components/PageHeader.vue'
import { fmtDate } from '../lib/format'
import { __ } from '../lib/translate'
import { useApi } from '../lib/use'

const { data, error, run } = useApi('visits', [])
onMounted(run)
</script>
