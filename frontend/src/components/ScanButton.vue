<template>
  <Button v-if="supported" :label="__('Scan with camera')" data-testid="scan-camera" @click="open = true" />
  <div v-if="open" class="fixed inset-0 z-50 grid place-items-center bg-black/70" data-testid="scan-dialog">
    <div class="w-[min(92vw,28rem)] rounded bg-white p-3">
      <video ref="video" class="aspect-[4/3] w-full rounded bg-black" autoplay playsinline muted />
      <p v-if="error" class="mt-2 text-red-700">{{ error }}</p>
      <div class="mt-2 flex justify-end"><Button :label="__('Close')" @click="stop" /></div>
    </div>
  </div>
</template>

<script setup>
import { Button } from 'frappe-ui'
import { nextTick, onBeforeUnmount, ref, watch } from 'vue'
import { __ } from '../lib/translate'

// Reads barcodes and QR codes with the browser's BarcodeDetector. Where it does not exist the button is hidden
// and the text box keeps working with a hardware scanner or typing.
const emit = defineEmits(['scan'])
const supported = typeof window !== 'undefined' && 'BarcodeDetector' in window && !!navigator.mediaDevices?.getUserMedia
const open = ref(false)
const video = ref(null)
const error = ref('')
let stream = null
let timer = null

async function start() {
  error.value = ''
  try {
    stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: 'environment' } })
    await nextTick()
    video.value.srcObject = stream
    const detector = new window.BarcodeDetector()
    timer = setInterval(async () => {
      try {
        const codes = await detector.detect(video.value)
        if (codes.length) {
          emit('scan', codes[0].rawValue)
          stop()
        }
      } catch {
        /* a frame that cannot be read is skipped */
      }
    }, 300)
  } catch (e) {
    error.value = __('The camera is not available')
  }
}
function stop() {
  clearInterval(timer)
  stream?.getTracks().forEach((t) => t.stop())
  stream = null
  open.value = false
}
watch(open, (v) => v && start())
onBeforeUnmount(stop)
</script>
