// High-contrast theme and reduced motion (F196): two classes on <html>, kept per browser.
// Reduced motion starts from the system setting; the page works without storage.
import { ref } from 'vue'

const KEYS = { contrast: 'rental-contrast', motion: 'rental-reduce-motion' }

function read(key, fallback) {
  try {
    const v = localStorage.getItem(key)
    return v === null ? fallback : v === '1'
  } catch {
    return fallback
  }
}

const systemMotion = () => typeof matchMedia === 'function' && matchMedia('(prefers-reduced-motion: reduce)').matches

export const highContrast = ref(read(KEYS.contrast, false))
export const reduceMotion = ref(read(KEYS.motion, systemMotion()))

export function applyAccess() {
  const el = document.documentElement
  el.classList.toggle('high-contrast', highContrast.value)
  el.classList.toggle('reduce-motion', reduceMotion.value)
}

function save(key, value) {
  try {
    localStorage.setItem(key, value ? '1' : '0')
  } catch {
    // private window: the choice lasts until reload
  }
}

export function toggleContrast() {
  highContrast.value = !highContrast.value
  save(KEYS.contrast, highContrast.value)
  applyAccess()
}

export function toggleMotion() {
  reduceMotion.value = !reduceMotion.value
  save(KEYS.motion, reduceMotion.value)
  applyAccess()
}
