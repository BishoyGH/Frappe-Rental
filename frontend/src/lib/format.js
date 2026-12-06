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
import { extraCalendar } from './access'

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
  const extra = fmtExtraCalendar(d)
  return extra ? `${text} (${extra})` : text
}

// Date in the chosen extra calendar(s): '' when none is chosen (F259). One formatter for every screen.
export function fmtExtraCalendar(d, mode = extraCalendar.value) {
  const parts = []
  if (mode === 'Coptic' || mode === 'Both') parts.push(fmtCoptic(d))
  if (mode === 'Hijri' || mode === 'Both') parts.push(fmtHijri(d))
  return parts.filter(Boolean).join(' / ')
}

const COPTIC_MONTHS = {
  en: ['Thout', 'Paopi', 'Hathor', 'Koiak', 'Tobi', 'Meshir', 'Paremhat', 'Paremoude', 'Pashons', 'Paoni', 'Epip', 'Mesori', 'Nasie'],
  ar: ['توت', 'بابه', 'هاتور', 'كيهك', 'طوبه', 'أمشير', 'برمهات', 'برمودة', 'بشنس', 'بؤونة', 'أبيب', 'مسرى', 'النسيء'],
}

// Coptic (year, month 1 to 13, day) of a Date; same maths as services/calendars.py
export function copticParts(d) {
  const jdn = Math.floor(Date.UTC(d.getFullYear(), d.getMonth(), d.getDate()) / 86400000) + 2440588
  const c = jdn - 1825030
  const year = Math.floor((4 * c + 1463) / 1461)
  const doy = c - (365 * (year - 1) + Math.floor(year / 4))
  return { year, month: Math.floor(doy / 30) + 1, day: (doy % 30) + 1 }
}

export function fmtCoptic(d) {
  const { year, month, day } = copticParts(d)
  const names = COPTIC_MONTHS[(lang() || 'en').startsWith('ar') ? 'ar' : 'en']
  return `${day} ${names[month - 1]} ${year}`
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
