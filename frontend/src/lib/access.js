// High-contrast theme and reduced motion (F196), low-bandwidth mode (F168) and plain-language mode (F200): classes on
// <html>, kept per browser. Reduced motion starts from the system setting and low-bandwidth mode from the browser's
// data-saver setting; the page works without storage.
import { ref } from 'vue'

const KEYS = { contrast: 'rental-contrast', motion: 'rental-reduce-motion', lowData: 'rental-low-data', plain: 'rental-plain-language', hijri: 'rental-hijri' }

function read(key, fallback) {
  try {
    const v = localStorage.getItem(key)
    return v === null ? fallback : v === '1'
  } catch {
    return fallback
  }
}

const systemMotion = () => typeof matchMedia === 'function' && matchMedia('(prefers-reduced-motion: reduce)').matches

const saveData = () => typeof navigator !== 'undefined' && navigator.connection?.saveData === true

export const lowData = ref(read(KEYS.lowData, saveData()))
export const plainLanguage = ref(read(KEYS.plain, false))
export const hijri = ref(read(KEYS.hijri, false))
export const highContrast = ref(read(KEYS.contrast, false))
export const reduceMotion = ref(read(KEYS.motion, systemMotion()))

export function applyAccess() {
  const el = document.documentElement
  el.classList.toggle('high-contrast', highContrast.value)
  el.classList.toggle('reduce-motion', reduceMotion.value || lowData.value)
  el.classList.toggle('low-data', lowData.value)
  el.classList.toggle('plain-language', plainLanguage.value)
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

export function toggleLowData() {
  lowData.value = !lowData.value
  save(KEYS.lowData, lowData.value)
  applyAccess()
}

export function togglePlain() {
  plainLanguage.value = !plainLanguage.value
  save(KEYS.plain, plainLanguage.value)
  applyAccess()
}

export function toggleHijri() {
  hijri.value = !hijri.value
  save(KEYS.hijri, hijri.value)
}
