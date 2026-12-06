<template>
  <span class="relative inline-flex align-middle" @mouseenter="open = true" @mouseleave="open = false">
    <button type="button" class="ms-1 grid h-4 w-4 place-items-center rounded-full border text-[10px] text-ink-gray-6" :aria-label="text" :aria-expanded="open" data-testid="tip" @focus="open = true" @blur="open = false" @keydown.esc="open = false">i</button>
    <span v-if="open" role="tooltip" class="absolute start-5 top-0 z-30 w-56 rounded bg-gray-900 p-2 text-xs font-normal text-white shadow-lg" data-testid="tip-text">{{ text }}</span>
  </span>
</template>

<script setup>
import { ref } from 'vue'

// A small "i" that explains a field or button in plain words, on hover, focus or tap (F212).
defineProps({ text: { type: String, required: true } })
const open = ref(false)
</script>
