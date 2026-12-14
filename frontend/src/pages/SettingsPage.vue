<template>
  <PageHeader :title="__('Settings')" :hint="__('Setup lives in the Desk; these are the shortcuts.')" />
  <ul class="space-y-1 p-4 text-sm" data-testid="settings-links">
    <li v-for="l in links" :key="l[1]"><a :href="l[1]" class="text-ink-blue-3 hover:underline">{{ l[0] }}</a></li>
  </ul>
</template>
<script setup>
import PageHeader from '../components/PageHeader.vue'
import { __ } from '../lib/translate'

const links = [
  [__('Rental Settings'), '/app/rental-settings'],
  [__('Rental Types'), '/app/rental-type'],
  [__('Rate cards'), '/app/rental-rate-card'],
  [__('Rental Units'), '/app/rental-unit'],
  [__('Terms templates'), '/app/rental-terms-template'],
  [__('Cancellation policies'), '/app/rental-cancellation-policy'],
]
</script>
