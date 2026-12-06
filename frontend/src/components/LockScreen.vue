<template>
  <div v-if="locked" class="fixed inset-0 z-[100] grid place-items-center bg-surface-white" role="dialog" aria-modal="true" data-testid="lock-screen">
    <div class="max-w-xs text-center">
      <p class="text-4xl" aria-hidden="true">🔒</p>
      <h2 class="mt-2 text-lg font-semibold">{{ __('Rental is locked') }}</h2>
      <p class="mt-1 text-ink-gray-6">{{ __('Use your fingerprint or face to continue.') }}</p>
      <p v-if="error" class="mt-2 text-red-700">{{ error }}</p>
      <Button class="mt-3" variant="solid" :label="__('Unlock')" data-testid="lock-unlock" @click="tryUnlock" />
      <div class="mt-2"><button class="text-sm text-ink-gray-5 underline" @click="turnOff">{{ __('Turn the lock off') }}</button></div>
    </div>
  </div>
</template>

<script setup>
import { Button } from 'frappe-ui'
import { onMounted, ref } from 'vue'
import { disable, locked, unlock, watchIdle } from '../lib/biolock'
import { __ } from '../lib/translate'

const error = ref('')
async function tryUnlock() {
  error.value = ''
  try {
    await unlock()
  } catch {
    error.value = __('That did not work. Try again.')
  }
}
// "Turn the lock off" is allowed from the lock screen so a lost or reset fingerprint cannot lock people out of the app.
function turnOff() {
  disable()
}
onMounted(() => {
  watchIdle()
  if (locked.value) tryUnlock()
})
</script>
