<template>
  <header class="flex items-center gap-2 border-b px-4 py-2.5">
    <h1 class="text-base font-semibold" data-testid="page-title">{{ __('Rental') }}</h1>
  </header>
  <div class="grid flex-1 place-items-center p-8 text-center text-ink-gray-5">
    <p>{{ __('The rental screens are being rebuilt on native Frappe and ERPNext documents.') }}</p>
  </div>
</template>

<script setup>
import { __ } from '../lib/translate'
</script>
