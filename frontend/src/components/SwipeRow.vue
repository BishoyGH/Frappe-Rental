<template>
  <div class="relative overflow-hidden rounded border" data-testid="swipe-row">
    <div class="absolute inset-0 flex items-center justify-between px-3 text-sm font-medium text-white">
      <span class="rounded bg-green-600 px-2 py-1" :style="{ opacity: dx > 0 ? 1 : 0 }">{{ rightLabel }}</span>
      <span class="rounded bg-blue-600 px-2 py-1" :style="{ opacity: dx < 0 ? 1 : 0 }">{{ leftLabel }}</span>
    </div>
    <div
      class="relative touch-pan-y bg-surface-white p-3"
      :style="{ transform: `translateX(${dx}px)`, transition: active ? 'none' : 'transform .15s' }"
      @pointerdown="down" @pointermove="move" @pointerup="up" @pointercancel="cancel"
    >
      <slot />
    </div>
  </div>
</template>

<script setup>
// Swipe right = primary action, swipe left = secondary (F165). A swipe must pass THRESHOLD pixels; a short drag springs back,
// so taps on links inside the row still work.
import { ref } from 'vue'

defineProps({ rightLabel: String, leftLabel: String })
const emit = defineEmits(['right', 'left'])
const THRESHOLD = 80
const dx = ref(0)
const active = ref(false)
let startX = 0
const down = (e) => { active.value = true; startX = e.clientX }
const move = (e) => { if (active.value) dx.value = Math.max(-140, Math.min(140, e.clientX - startX)) }
const up = () => {
  if (dx.value >= THRESHOLD) emit('right')
  else if (dx.value <= -THRESHOLD) emit('left')
  cancel()
}
const cancel = () => { active.value = false; dx.value = 0 }
</script>
