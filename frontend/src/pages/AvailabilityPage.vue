<template>
  <PageHeader :title="__('Availability')" :hint="__('Pick a period to see which units are free and their price.')" />
  <div class="flex-1 space-y-4 overflow-auto p-4">
    <form class="flex flex-wrap items-end gap-3" @submit.prevent="search">
      <label class="text-sm">{{ __('From') }}<br /><input v-model="start" type="datetime-local" required :class="inputClass" data-testid="av-start" /></label>
      <label class="text-sm">{{ __('To') }}<br /><input v-model="end" type="datetime-local" required :class="inputClass" data-testid="av-end" /></label>
      <label class="text-sm">{{ __('Type') }}<br />
        <select :aria-label="__('Type')" v-model="type" :class="inputClass" data-testid="av-type"><option value="">{{ __('All') }}</option><option v-for="t in options?.types || []" :key="t">{{ t }}</option></select>
      </label>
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
import { Button } from 'frappe-ui'
import { onMounted, ref } from 'vue'
import ErrorLine from '../components/ErrorLine.vue'
import PageHeader from '../components/PageHeader.vue'
import { api } from '../lib/api'
import { __ } from '../lib/translate'
import { inputClass, localInput, toServer, useApi } from '../lib/use'

const now = new Date()
const start = ref(localInput(new Date(now.getTime() + 3600e3)))
const end = ref(localInput(new Date(now.getTime() + 25 * 3600e3)))
const type = ref('')
const searched = ref(false)
const options = ref(null)
const { data, error, run } = useApi('availability', [])
async function search() {
  await run({ start: toServer(start.value), end: toServer(end.value), rental_type: type.value })
  searched.value = true
}
onMounted(async () => (options.value = await api('booking_options')))
</script>
