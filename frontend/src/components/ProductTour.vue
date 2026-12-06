<template>
  <div v-if="active" class="fixed inset-0 z-[90]" role="dialog" aria-modal="true" :aria-label="__('Product tour')" data-testid="tour">
    <div class="absolute inset-0 bg-black/40" role="presentation" tabindex="-1" @click="finish" />
    <div v-if="box" class="pointer-events-none absolute rounded ring-4 ring-blue-400" :style="box" data-testid="tour-spot" />
    <div class="absolute w-[min(92vw,22rem)] rounded bg-white p-4 shadow-xl" :style="card">
      <p class="text-xs text-ink-gray-5" data-testid="tour-count">{{ __('Step {0} of {1}', [step + 1, STEPS.length]) }}</p>
      <h3 class="mt-1 text-base font-semibold" data-testid="tour-title">{{ __(current.title) }}</h3>
      <p class="mt-1 text-ink-gray-7">{{ __(current.text) }}</p>
      <div class="mt-3 flex items-center gap-2">
        <button class="text-sm text-ink-gray-5 underline" data-testid="tour-skip" @click="finish">{{ __('Skip') }}</button>
        <span class="flex-1" />
        <Button v-if="step > 0" :label="__('Back')" @click="prev" />
        <Button variant="solid" :label="step === STEPS.length - 1 ? __('Done') : __('Next')" data-testid="tour-next" @click="next" />
      </div>
    </div>
  </div>
</template>

<script setup>
import { Button } from 'frappe-ui'
import { computed, nextTick, ref, watch } from 'vue'
import { STEPS, active, finish, next, prev, step } from '../lib/tour'
import { __ } from '../lib/translate'

const rect = ref(null)
const current = computed(() => STEPS[step.value])

async function locate() {
  await nextTick()
  const el = document.querySelector(`[data-tour="${current.value.target}"]`)
  const r = el?.getBoundingClientRect()
  rect.value = r && r.width ? r : null
}
watch([active, step], () => active.value && locate(), { immediate: true })

const box = computed(() => {
  const r = rect.value
  return r ? { top: `${r.top - 4}px`, left: `${r.left - 4}px`, width: `${r.width + 8}px`, height: `${r.height + 8}px` } : null
})
const card = computed(() => {
  const r = rect.value
  if (!r) return { top: '30%', left: '50%', transform: 'translateX(-50%)' }
  const left = Math.min(Math.max(8, r.right + 12), Math.max(8, window.innerWidth - 360))
  return { top: `${Math.min(Math.max(8, r.top), window.innerHeight - 220)}px`, left: `${left}px` }
})
</script>
