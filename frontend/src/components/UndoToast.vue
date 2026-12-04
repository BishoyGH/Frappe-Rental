<template>
  <div class="pointer-events-none fixed inset-x-0 bottom-4 z-50 flex flex-col items-center gap-2 px-4" aria-live="polite" data-testid="undo-toasts">
    <div v-for="p in pending" :key="p.id" class="pointer-events-auto flex items-center gap-3 rounded bg-surface-gray-7 px-4 py-2 text-ink-white shadow-lg" data-testid="undo-toast">
      <span>{{ p.label }}</span>
      <button type="button" class="font-semibold underline" data-testid="undo-button" @click="undo(p.id)">{{ __('Undo') }}</button>
    </div>
  </div>
</template>

<script setup>
import { pending, undo } from '../lib/undo'
import { __ } from '../lib/translate'
</script>
