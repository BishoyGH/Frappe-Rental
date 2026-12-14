<template>
  <PageHeader :title="__('Availability')" :hint="__('Pick a period to see which units are free and their price.')" />
  <div class="flex-1 space-y-4 overflow-auto p-4">
    <form class="flex flex-wrap items-end gap-3" @submit.prevent="search">
      <FormControl v-model="start" type="datetime-local" :label="__('From')" required data-testid="av-start" />
      <FormControl v-model="end" type="datetime-local" :label="__('To')" required data-testid="av-end" />
      <FormControl v-model="type" type="select" :label="__('Type')" :options="typeOptions(__('All'))" data-testid="av-type" />
      <Button type="submit" variant="solid" data-testid="av-search">{{ __('Search') }}</Button>
    </form>
    <ErrorLine :message="error" />
    <table class="w-full text-sm" data-testid="av-results">
      <tbody>
        <tr v-for="r in data || []" :key="r.rental_unit" class="border-t">
          <td class="p-2">{{ r.rental_unit }}</td><td class="p-2">{{ r.rental_item }}</td><td class="p-2">{{ r.location }}</td>
          <td class="p-2 text-end">{{ r.price == null ? '' : r.price }} {{ r.currency }}</td>
        </tr>
        <tr v-if="searched && !(data || []).length"><td class="p-4 text-center text-ink-gray-5">{{ __('No unit is free for this period') }}</td></tr>
      </tbody>
    </table>
  </div>
</template>
<script setup>
import { Button, FormControl } from 'frappe-ui'
import { onMounted, ref } from 'vue'
import ErrorLine from '../components/ErrorLine.vue'
import PageHeader from '../components/PageHeader.vue'
import { api } from '../lib/api'
import { __ } from '../lib/translate'
import { localInput, toServer, useApi } from '../lib/use'

const now = new Date()
const start = ref(localInput(new Date(now.getTime() + 3600e3)))
const end = ref(localInput(new Date(now.getTime() + 25 * 3600e3)))
const type = ref('')
const searched = ref(false)
const options = ref(null)
const typeOptions = (first) => [{ label: first, value: '' }, ...(options.value?.types || []).map((t) => ({ label: t, value: t }))]
const { data, error, run } = useApi('availability', [])
async function search() {
  await run({ start: toServer(start.value), end: toServer(end.value), rental_type: type.value })
  searched.value = true
}
onMounted(async () => (options.value = await api('booking_options')))
</script>
