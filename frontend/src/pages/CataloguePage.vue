<template>
  <PageHeader :title="__('Catalogue')" :hint="__('What can be rented, and each unit with its status.')">
    <a href="/app/rental-item/new"><Button>{{ __('New item') }}</Button></a>
  </PageHeader>
  <div class="flex-1 space-y-4 overflow-auto p-4 text-sm">
    <FormControl v-model="q" type="search" class="max-w-xs" :placeholder="__('Search')" :aria-label="__('Search')" data-testid="cat-search" @input="load" />
    <ErrorLine :message="error" />
    <table class="w-full" data-testid="cat-units">
      <tr v-for="u in data?.units || []" :key="u.name" class="border-t">
        <td class="p-2">{{ u.unit_name }}</td><td class="p-2">{{ u.rental_item }}</td><td class="p-2">{{ u.location }}</td><td class="p-2"><StatusBadge :status="u.status" /></td>
      </tr>
      <tr v-if="!(data?.units || []).length"><td class="p-4 text-center text-ink-gray-5">{{ __('Nothing here') }}</td></tr>
    </table>
  </div>
</template>
<script setup>
import { Button, FormControl } from 'frappe-ui'
import { onMounted, ref } from 'vue'
import ErrorLine from '../components/ErrorLine.vue'
import PageHeader from '../components/PageHeader.vue'
import StatusBadge from '../components/StatusBadge.vue'
import { __ } from '../lib/translate'
import { useApi } from '../lib/use'

const q = ref('')
const { data, error, run } = useApi('catalogue')
const load = () => run({ q: q.value })
onMounted(load)
</script>
