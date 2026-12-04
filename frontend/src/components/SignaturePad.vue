<template>
  <div data-testid="sig-pad">
    <canvas
      ref="canvas"
      class="w-full touch-none rounded border bg-white"
      style="height: 160px; touch-action: none"
      role="img"
      :aria-label="__('Signature area. Draw your signature with your finger or mouse.')"
      data-testid="sig-canvas"
      @pointerdown="down"
      @pointermove="move"
      @pointerup="up"
      @pointercancel="up"
      @pointerleave="up"
    />
    <div class="mt-1 flex items-center gap-2">
      <Button size="sm" :label="__('Clear')" data-testid="sig-clear" @click="clear" />
      <span class="text-sm text-ink-gray-5">{{ empty ? __('Draw your signature above') : __('Looks good') }}</span>
    </div>
  </div>
</template>

<script setup>
// Signature pad for touch (F161): pointer events with touch-action none so the page does not scroll while
// signing, strokes sized for a finger, high-DPI canvas. v-model holds a PNG data URL, or '' while empty.
import { Button } from 'frappe-ui'
import { onMounted, ref } from 'vue'
import { __ } from '../lib/translate'

const model = defineModel({ type: String, default: '' })
const canvas = ref(null)
const empty = ref(true)
let drawing = false
let last = null

function ctx() {
  return canvas.value.getContext('2d')
}

function setup() {
  const c = canvas.value
  const ratio = window.devicePixelRatio || 1
  c.width = c.clientWidth * ratio
  c.height = 160 * ratio
  const g = ctx()
  g.scale(ratio, ratio)
  g.lineWidth = 3
  g.lineCap = 'round'
  g.lineJoin = 'round'
  g.strokeStyle = '#111'
}

onMounted(setup)

function point(e) {
  const r = canvas.value.getBoundingClientRect()
  return { x: e.clientX - r.left, y: e.clientY - r.top }
}

function down(e) {
  drawing = true
  canvas.value.setPointerCapture?.(e.pointerId)
  last = point(e)
  // a dot, so a tap alone leaves a mark
  const g = ctx()
  g.beginPath()
  g.moveTo(last.x, last.y)
  g.lineTo(last.x + 0.01, last.y)
  g.stroke()
}

function move(e) {
  if (!drawing) return
  const p = point(e)
  const g = ctx()
  g.beginPath()
  g.moveTo(last.x, last.y)
  g.lineTo(p.x, p.y)
  g.stroke()
  last = p
  empty.value = false
}

function up() {
  if (!drawing) return
  drawing = false
  if (!empty.value) model.value = canvas.value.toDataURL('image/png')
}

function clear() {
  const c = canvas.value
  ctx().clearRect(0, 0, c.width, c.height)
  empty.value = true
  model.value = ''
}
</script>
