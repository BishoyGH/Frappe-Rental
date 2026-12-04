const STATUS_THEME = {
  Draft: 'gray',
  Hold: 'orange',
  Confirmed: 'blue',
  'Checked Out': 'violet',
  Returned: 'green',
  Closed: 'green',
  Cancelled: 'red',
  'No Show': 'red',
  // contracts
  'In Review': 'orange',
  'Awaiting Signature': 'orange',
  Active: 'green',
  Suspended: 'orange',
  Ending: 'orange',
  Ended: 'gray',
  Terminated: 'red',
  Renewed: 'blue',
  // visits
  Planned: 'blue',
  Done: 'green',
}
import { hijri } from './access'

// The page language (set by the server from the user's language), so dates and numbers follow it
const lang = () => document.documentElement.lang || undefined

export const statusTheme = (s) => STATUS_THEME[s] || 'gray'

export function fmtDate(value, withTime = false) {
  if (!value) return ''
  const d = new Date(String(value).replace(' ', 'T'))
  if (Number.isNaN(d.getTime())) return value
  const opts = { day: 'numeric', month: 'short' }
  if (withTime) Object.assign(opts, { year: 'numeric', hour: '2-digit', minute: '2-digit' })
  const text = d.toLocaleString(lang(), opts)
  return hijri.value ? `${text} (${fmtHijri(d)})` : text
}

// Islamic (Umm al-Qura) calendar date of a Date (F193); empty when the browser has no such calendar
export function fmtHijri(d) {
  try {
    return new Intl.DateTimeFormat(lang(), { calendar: 'islamic-umalqura', day: 'numeric', month: 'short', year: 'numeric' }).format(d)
  } catch {
    return ''
  }
}

// Number in the viewer's locale (F194); with a currency code it is shown as money, otherwise as a plain amount
export function fmtMoney(value, currency) {
  const n = Number(value || 0)
  if (currency) {
    try {
      return n.toLocaleString(lang(), { style: 'currency', currency })
    } catch {
      /* unknown code: fall through to the plain amount */
    }
  }
  return n.toLocaleString(lang(), { minimumFractionDigits: 0, maximumFractionDigits: 2 })
}

export const fmtNumber = (value, digits = 0) => Number(value || 0).toLocaleString(lang(), { maximumFractionDigits: digits })

export function fromNow(value, now) {
  if (!value) return ''
  const parse = (v) => new Date(String(v).replace(' ', 'T')).getTime()
  const sec = ((now ? parse(now) : Date.now()) - parse(value)) / 1000
  const rtf = new Intl.RelativeTimeFormat(lang(), { numeric: 'auto' })
  for (const [unit, s] of [['day', 86400], ['hour', 3600], ['minute', 60]]) {
    if (Math.abs(sec) >= s) return rtf.format(-Math.round(sec / s), unit)
  }
  return rtf.format(0, 'minute')
}

// Per-viewer convenience only (columns picked); never required state.
export function stored(key, fallback) {
  try {
    const v = localStorage.getItem(key)
    return v ? JSON.parse(v) : fallback
  } catch {
    return fallback
  }
}
export function store(key, value) {
  try {
    localStorage.setItem(key, JSON.stringify(value))
  } catch {
    /* storage unavailable */
  }
}

// Server datetimes are naive "YYYY-MM-DD HH:MM:SS"; treat them as wall-clock times on both sides.
export const parseDt = (v) => new Date(String(v).replace(' ', 'T'))
const pad = (n) => String(n).padStart(2, '0')
export const toDt = (d) =>
  `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}:00`
export const toInput = (d) => toDt(d).slice(0, 16).replace(' ', 'T')
export const fromInput = (v) => (v ? v.replace('T', ' ') + (v.length === 16 ? ':00' : '') : '')
export const addDays = (d, n) => {
  const x = new Date(d)
  x.setDate(x.getDate() + n)
  return x
}
export const startOfDay = (d) => {
  const x = new Date(d)
  x.setHours(0, 0, 0, 0)
  return x
}

// Short weekday name in the page language
export const fmtWeekday = (d) => d.toLocaleDateString(lang(), { weekday: 'short' })
