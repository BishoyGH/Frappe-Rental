<template>
  <Button v-if="supported" :label="reading ? __('Hold the phone near the tag…') : __('Tap an NFC tag')" :loading="reading" data-testid="scan-nfc" @click="start" />
  <span v-if="error" class="text-sm text-red-700" data-testid="nfc-error">{{ error }}</span>
</template>

<script setup>
import { Button } from 'frappe-ui'
import { onBeforeUnmount, ref } from 'vue'
import { __ } from '../lib/translate'

// Reads an NFC tag with Web NFC (Chrome on Android). The tag's serial number is what a unit stores in its "NFC tag"
// field. Where the browser has no Web NFC the button is hidden and scanning or typing keep working (F166).
const emit = defineEmits(['scan'])
const supported = typeof window !== 'undefined' && 'NDEFReader' in window
const reading = ref(false)
const error = ref('')
let abort = null

async function start() {
  error.value = ''
  try {
    const reader = new window.NDEFReader()
    abort = new AbortController()
    await reader.scan({ signal: abort.signal })
    reading.value = true
    reader.onreading = (event) => {
      emit('scan', event.serialNumber)
      stop()
    }
    reader.onreadingerror = () => (error.value = __('That tag could not be read. Try again.'))
  } catch {
    reading.value = false
    error.value = __('NFC is not available or was not allowed')
  }
}
function stop() {
  abort?.abort()
  abort = null
  reading.value = false
}
onBeforeUnmount(stop)
</script>
