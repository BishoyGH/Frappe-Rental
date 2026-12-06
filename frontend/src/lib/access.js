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
// Extra calendar shown after dates (F259, F193): '', 'Hijri', 'Coptic' or 'Both'. Starts from the server setting
// (Rental Settings or the user's own choice), then the browser's own choice wins.
const MODES = ['', 'Hijri', 'Coptic', 'Both']
function readCalendar() {
  try {
    const v = localStorage.getItem('rental-calendar')
    if (v !== null) return MODES.includes(v) ? v : ''
    if (localStorage.getItem(KEYS.hijri) === '1') return 'Hijri'
  } catch {
    /* storage unavailable */
  }
  const boot = (typeof window !== 'undefined' && window.rental_boot && window.rental_boot.calendar) || ''
  return MODES.includes(boot) ? boot : ''
}
export const extraCalendar = ref(readCalendar())
export const hijri = extraCalendar

// Digits (F262): the person's choice, else the server setting, else Arabic-Indic for an Arabic page
const NUMERALS = ['Western', 'Arabic-Indic']
function readNumerals() {
  try {
    const v = localStorage.getItem('rental-numerals')
    if (NUMERALS.includes(v)) return v
  } catch {
    /* storage unavailable */
  }
  const boot = typeof window !== 'undefined' && window.rental_boot && window.rental_boot.numerals
  if (NUMERALS.includes(boot)) return boot
  return typeof document !== 'undefined' && (document.documentElement.lang || '').startsWith('ar') ? 'Arabic-Indic' : 'Western'
}
export const numerals = ref(readNumerals())
export function cycleNumerals() {
  numerals.value = numerals.value === 'Western' ? 'Arabic-Indic' : 'Western'
  try {
    localStorage.setItem('rental-numerals', numerals.value)
  } catch {
    /* the choice lasts until reload */
  }
}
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

export function cycleCalendar() {
  extraCalendar.value = MODES[(MODES.indexOf(extraCalendar.value) + 1) % MODES.length]
  try {
    localStorage.setItem('rental-calendar', extraCalendar.value)
  } catch {
    /* the choice lasts until reload */
  }
}
