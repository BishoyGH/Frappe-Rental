<template>
  <div data-testid="files-panel">
    <div v-if="error" class="mb-2 rounded bg-red-50 p-2 text-red-700" data-testid="fp-error">{{ error }}</div>
    <div class="mb-3 flex flex-wrap items-center gap-2">
      <input type="file" :aria-label="__('Upload a file')" accept="image/*,application/pdf,text/plain,audio/*" data-testid="fp-upload" @change="upload" />
      <Button v-if="canRecord" size="sm" :label="recording ? __('Stop recording') : __('Record voice note')" :variant="recording ? 'solid' : 'subtle'" :theme="recording ? 'red' : 'gray'" data-testid="fp-record" @click="toggleRecord" />
      <label class="text-sm text-ink-gray-6">
        {{ __('Mark up a photo') }}
        <input type="file" accept="image/*" data-testid="fp-annotate-pick" @change="pickForAnnotation" />
      </label>
    </div>

    <div v-if="annotating" class="mb-3 rounded border p-2" data-testid="fp-annotator">
      <div class="mb-2 flex flex-wrap items-center gap-2">
        <button v-for="c in colours" :key="c" type="button" class="h-6 w-6 rounded-full border-2" :style="{ background: c, borderColor: c === ink ? '#000' : 'transparent' }" :aria-label="c" @click="ink = c" />
        <Button size="sm" :label="__('Undo')" data-testid="fp-undo" @click="undo" />
        <Button size="sm" variant="solid" :label="__('Save marked photo')" data-testid="fp-save-annotation" @click="saveAnnotation" />
        <Button size="sm" :label="__('Cancel')" @click="annotating = false" />
      </div>
      <canvas ref="canvas" class="max-w-full touch-none rounded border" data-testid="fp-canvas" @pointerdown="down" @pointermove="move" @pointerup="up" @pointerleave="up" />
    </div>

    <p v-if="loaded && !files.length" class="text-ink-gray-5" data-testid="fp-empty">{{ __('No files yet.') }}</p>
    <ul class="space-y-2">
      <li v-for="f in files" :key="f.name" class="flex items-center gap-3" data-testid="fp-file">
        <audio v-if="isAudio(f)" :src="f.file_url" controls class="h-8" />
        <img v-else-if="isImage(f)" :src="f.file_url" :alt="f.file_name" class="h-14 w-14 rounded border object-cover" />
        <a :href="f.file_url" target="_blank" class="text-ink-blue-3 hover:underline">{{ f.file_name }}</a>
      </li>
    </ul>
  </div>
</template>

<script setup>
import { Button } from 'frappe-ui'
import { nextTick, onMounted, ref } from 'vue'
import { api } from '../lib/api'
import { __ } from '../lib/translate'

const props = defineProps({ doctype: { type: String, required: true }, name: { type: String, required: true } })
const files = ref([])
const loaded = ref(false)
const error = ref('')
const recording = ref(false)
const canRecord = typeof window !== 'undefined' && !!window.MediaRecorder && !!navigator.mediaDevices
const colours = ['#dc2626', '#2563eb', '#16a34a', '#000000']
const ink = ref(colours[0])
const annotating = ref(false)
const canvas = ref(null)
let image = null
let strokes = []
let drawing = null
let recorder = null
let chunks = []
const errText = (e) => e.messages?.[0] || e.message || __('Something went wrong')
const isAudio = (f) => /\.(webm|ogg|m4a|mp3)$/i.test(f.file_name)
const isImage = (f) => /\.(png|jpe?g)$/i.test(f.file_name)
const toDataUrl = (blob) => new Promise((res, rej) => { const r = new FileReader(); r.onload = () => res(r.result); r.onerror = rej; r.readAsDataURL(blob) })

async function load() {
  try {
    files.value = await api('attachments.list_files', { doctype: props.doctype, name: props.name })
  } catch (e) {
    error.value = errText(e)
  }
  loaded.value = true
}
async function send(fileName, dataUrl) {
  error.value = ''
  try {
    await api('attachments.add_file', { doctype: props.doctype, name: props.name, file_name: fileName, data_url: dataUrl })
    await load()
  } catch (e) {
    error.value = errText(e)
  }
}
async function upload(ev) {
  const file = ev.target.files?.[0]
  if (file) await send(file.name, await toDataUrl(file))
  ev.target.value = ''
}

// Voice notes (F162)
async function toggleRecord() {
  if (recording.value) return recorder.stop()
  try {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true })
    recorder = new MediaRecorder(stream)
    chunks = []
    recorder.ondataavailable = (e) => chunks.push(e.data)
    recorder.onstop = async () => {
      stream.getTracks().forEach((t) => t.stop())
      recording.value = false
      const blob = new Blob(chunks, { type: recorder.mimeType || 'audio/webm' })
      await send(`Voice note ${new Date().toISOString().slice(0, 16).replace('T', ' ')}`, await toDataUrl(blob))
    }
    recorder.start()
    recording.value = true
  } catch (e) {
    error.value = __('The microphone is not available')
  }
}

// Photo markup (F160): draw on the picture, then upload the flattened PNG
async function pickForAnnotation(ev) {
  const file = ev.target.files?.[0]
  ev.target.value = ''
  if (!file) return
  const url = await toDataUrl(file)
  image = new Image()
  image.onload = async () => {
    annotating.value = true
    strokes = []
    await nextTick()
    const scale = Math.min(1, 900 / image.width)
    canvas.value.width = Math.round(image.width * scale)
    canvas.value.height = Math.round(image.height * scale)
    redraw()
  }
  image.src = url
}
function redraw() {
  const c = canvas.value
  const ctx = c.getContext('2d')
  ctx.drawImage(image, 0, 0, c.width, c.height)
  ctx.lineWidth = Math.max(3, c.width / 200)
  ctx.lineCap = 'round'
  for (const s of strokes) {
    ctx.strokeStyle = s.ink
    ctx.beginPath()
    s.points.forEach(([x, y], i) => (i ? ctx.lineTo(x, y) : ctx.moveTo(x, y)))
    ctx.stroke()
  }
}
function point(e) {
  const r = canvas.value.getBoundingClientRect()
  return [((e.clientX - r.left) * canvas.value.width) / r.width, ((e.clientY - r.top) * canvas.value.height) / r.height]
}
function down(e) { drawing = { ink: ink.value, points: [point(e)] }; strokes.push(drawing) }
function move(e) { if (drawing) { drawing.points.push(point(e)); redraw() } }
function up() { drawing = null }
function undo() { strokes.pop(); redraw() }
async function saveAnnotation() {
  const data = canvas.value.toDataURL('image/png')
  annotating.value = false
  await send('annotated photo', data)
}
onMounted(load)
</script>
