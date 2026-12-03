// Dark mode (F093): frappe-ui colours follow the data-theme attribute on <html>.
// Choice is light, dark or auto (follow the system); kept per browser, the page works without storage.
import { ref } from 'vue'

const KEY = 'rental-theme'
const MODES = ['auto', 'light', 'dark']

function read() {
  try {
    const v = localStorage.getItem(KEY)
    return MODES.includes(v) ? v : 'auto'
  } catch {
    return 'auto'
  }
}

export const mode = ref(read())

const systemDark = () => typeof matchMedia === 'function' && matchMedia('(prefers-color-scheme: dark)').matches

export function resolve(m) {
  return m === 'auto' ? (systemDark() ? 'dark' : 'light') : m
}

export function applyTheme(m = mode.value) {
  document.documentElement.setAttribute('data-theme', resolve(m))
}

export function setMode(m) {
  if (!MODES.includes(m)) return
  mode.value = m
  try {
    localStorage.setItem(KEY, m)
  } catch {
    // private window: the choice lasts until reload
  }
  applyTheme(m)
}

export function cycleMode() {
  setMode(MODES[(MODES.indexOf(mode.value) + 1) % MODES.length])
}

export function initTheme() {
  applyTheme()
  if (typeof matchMedia === 'function') {
    matchMedia('(prefers-color-scheme: dark)').addEventListener?.('change', () => mode.value === 'auto' && applyTheme())
  }
}
