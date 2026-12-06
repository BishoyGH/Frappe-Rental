// Product tour and tooltips (F212). A short walk through the main areas, shown once to a new user and available
// again from Help and Settings. Steps point at elements by their data-tour attribute; a step whose element is not
// on screen is shown centred, so the tour never breaks when a page changes. Seen-state is kept per browser.
import { ref } from 'vue'

const KEY = 'rental-tour-done'

export const STEPS = [
  { target: 'nav', title: 'Your menu', text: 'Everything lives in this menu: bookings, the calendar, hand-overs, contracts and setup.' },
  { target: 'search', title: 'Find anything', text: 'Press Ctrl+K (or Cmd+K) to search bookings, customers and units, or to jump to any page.' },
  { target: 'dashboard', title: 'Your day at a glance', text: 'The dashboard shows what is arriving, leaving and overdue today. Use Customise to arrange it your way.' },
  { target: 'handovers', title: 'Hand-overs', text: 'Scan a barcode or tap an NFC tag to hand an item out or take it back. It keeps working offline.' },
  { target: 'help', title: 'Need help?', text: 'The Help page has short guides in plain language. You can replay this tour there at any time.' },
]

function done() {
  try {
    return localStorage.getItem(KEY) === '1'
  } catch {
    return false
  }
}

export const active = ref(false)
export const step = ref(0)

export function start() {
  step.value = 0
  active.value = true
}

export function finish() {
  active.value = false
  try {
    localStorage.setItem(KEY, '1')
  } catch {
    /* the tour may show again next visit */
  }
}

export function next() {
  if (step.value >= STEPS.length - 1) finish()
  else step.value += 1
}

export function prev() {
  step.value = Math.max(0, step.value - 1)
}

export function startIfNew() {
  // Not for automated browsers (the end-to-end specs), where an overlay would block every click.
  if (!done() && !navigator.webdriver) start()
}
