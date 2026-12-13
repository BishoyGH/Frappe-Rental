// Regenerates the figures of the English course (website/public/figures) from a running demo site.
// Always the English UI. Data comes from frappe_rental.tests.docs_data (Nile Rentals). Run from e2e/:
//   scripts/cloud-bench.sh docs-shots 16      (seeds, serves, runs this, stops)
// Full figures are 1920x1050; step figures are 1560x600 with numbered badges on the fields the text names.
import fs from 'node:fs'
import path from 'node:path'
import { createRequire } from 'node:module'
const require = createRequire(path.resolve(process.cwd(), 'package.json'))
const { chromium } = require('@playwright/test')
const root = path.resolve(import.meta.dirname, '..')
const base = process.env.BASE_URL || 'http://127.0.0.1:8000'
const out = process.env.FIG_DIR || path.join(root, 'website/public/figures')
fs.mkdirSync(out, { recursive: true })
const browser = await chromium.launch({ executablePath: process.env.PW_CHROMIUM || undefined })
const ctx = await browser.newContext({ viewport: { width: 1920, height: 1050 }, locale: 'en-US' })
await ctx.route('**/socket.io/**', (r) => r.abort())
await ctx.route('**/favicon.ico', (r) => r.abort())
const page = await ctx.newPage()
await page.request.post(`${base}/api/method/login`, { data: { usr: 'Administrator', pwd: process.env.ADMIN_PASSWORD || 'admin' } })
await page.addInitScript(() => localStorage.setItem('rental-tour-done', '1'))
const api = async (m, data) => (await (await page.request.post(`${base}/api/method/frappe_rental.api.${m}`, { data, headers: { 'X-Frappe-CSRF-Token': 'test' } })).json()).message
const res = async (dt, filters, f = 'name') => (await (await page.request.get(`${base}/api/resource/${dt}`, { params: { filters: JSON.stringify(filters), fields: JSON.stringify([f]), limit: 1 } })).json()).data?.[0]?.[f]

const settle = async () => { await page.waitForLoadState('networkidle').catch(() => {}); await page.waitForTimeout(500) }
const go = async (u) => { await page.goto(`${base}/rental/${u}`); await settle() }
const sizeTo = (w, h) => page.setViewportSize({ width: w, height: h })
async function badges(texts) { // numbered badge + outline on the first visible element whose text matches
  await page.evaluate((texts) => {
    texts.forEach((t, i) => {
      const els = [...document.querySelectorAll('label,button,a,span,div,h3')].filter((e) => e.children.length < 3 && e.textContent.trim().startsWith(t) && e.offsetParent)
      const el = els.find((e) => e.textContent.trim() === t) || els[0]
      if (!el) return
      const r = el.getBoundingClientRect()
      const box = document.createElement('div')
      box.style.cssText = `position:fixed;left:${r.left - 4}px;top:${r.top - 3}px;width:${r.width + 8}px;height:${r.height + 6}px;border:2px solid #0ea5e9;border-radius:6px;z-index:99999;pointer-events:none`
      const n = document.createElement('div')
      n.textContent = i + 1
      n.style.cssText = `position:fixed;left:${r.left - 18}px;top:${r.top - 14}px;width:22px;height:22px;border-radius:50%;background:#0ea5e9;color:#fff;font:700 13px sans-serif;display:flex;align-items:center;justify-content:center;z-index:99999;box-shadow:0 0 0 2px #fff`
      document.body.append(box, n)
    })
  }, texts)
}
async function fig(name, { url, full = false, hl = [], prep, size } = {}) {
  if (url) await go(url)
  if (prep) await prep()
  await sizeTo(...(size || (full ? [1920, 1050] : [1560, 600])))
  await page.waitForTimeout(250)
  if (hl.length) await badges(hl)
  await page.screenshot({ path: path.join(out, `${name}.en.png`) })
  await page.evaluate(() => document.querySelectorAll('body > div[style*="z-index:99999"]').forEach((e) => e.remove()))
  console.log('fig', name)
}
const expandAll = () => page.evaluate(() => document.querySelectorAll('aside button, nav button').forEach((b) => b.getAttribute('aria-expanded') === 'false' && b.click()))
const click = async (t) => { await page.getByRole('button', { name: t, exact: true }).first().click(); await settle() }


const inp = (id) => page.locator(`[data-testid="${id}"] input, input[data-testid="${id}"]`).first()
const pickLink = async (id, text, opt) => { await inp(id).click(); await inp(id).fill(text); await page.getByRole('option', { name: opt || text }).first().click(); await page.waitForTimeout(300) }
const fillBooking = async (upto) => {
  await go('bookings/new')
  const steps = [
    async () => pickLink('customer', 'Omar', 'Omar Khaled'),
    async () => { await page.locator('[data-testid="rental-type"][role="combobox"], [data-testid="rental-type"] [role="combobox"]').first().click(); await page.getByRole('option', { name: 'Camera', exact: true }).click() },
    async () => { const d = (n) => new Date(Date.now() + n * 864e5).toISOString().slice(0, 10); await inp('from').fill(`${d(20)}T10:00`); await inp('to').fill(`${d(22)}T10:00`) },
    async () => pickLink('line-item', 'Canon', 'Canon R6 camera kit'),
  ]
  for (let i = 0; i < upto; i++) await steps[i]()
  await settle()
}

// Bookings in the states the course shows.
const omar = await res('Rental Booking', { customer: 'Omar Khaled' })
const sara = await res('Rental Booking', { customer: 'Sara Mahmoud' })
const nile = await res('Rental Booking', { customer: 'Nile Studios' })
const stateOf = async (n) => res('Rental Booking', { name: n }, 'status')
if (omar && (await stateOf(omar)) === 'Draft') await api('booking.create_hold', { name: omar })
if (sara && (await stateOf(sara)) === 'Draft') { await api('booking.create_hold', { name: sara }); await api('booking.confirm', { name: sara }) }
if (nile && (await stateOf(nile)) === 'Draft') await api('booking.create_hold', { name: nile })

// Page level
for (const [n, u] of [['dashboard', 'dashboard'], ['getting-started', 'getting-started'], ['items-list', 'items'], ['items', 'items'], ['units-list', 'units'], ['units', 'units'], ['cust-list', 'customers'], ['customers', 'customers'],
  ['rates', 'rate-cards'], ['rate-cards', 'rate-cards'], ['avail', 'availability'], ['availability', 'availability'], ['avail-results', 'availability'], ['cal', 'calendar'], ['calendar', 'calendar'],
  ['hand', 'handovers'], ['handovers', 'handovers'], ['today', 'today-board'], ['today-board', 'today-board'], ['billing-calendar', 'billing-calendar'], ['help', 'help'], ['settings', 'settings'],
  ['bookings-list', 'bookings'], ['items-new', 'items/new'], ['units-new', 'units/new'], ['customers-new', 'customers/new'], ['booking-new', 'bookings/new']]) await fig(n, { url: u, full: true })
await fig('book-filters', { url: 'bookings' })
await fig('book-status-filter', { url: 'bookings' })
await fig('book-create-btn', { url: 'bookings', hl: ['Create'] })
await fig('side-top', { url: 'dashboard', prep: expandAll, size: [1560, 600] })
await fig('side-bottom', { url: 'dashboard', prep: async () => { await expandAll(); await page.evaluate(() => document.querySelector('aside, nav')?.scrollTo(0, 99999)) } })
await fig('trail', { url: 'bookings', hl: ['Rental'] })
await fig('dash-tiles', { url: 'dashboard', hl: ['Active bookings', 'Checked out', 'Overdue', 'Revenue this month'] })
await fig('dash-boxes', { url: 'dashboard', hl: ['Arrivals today', 'Departures today', 'In use', 'Overdue returns'] })
await fig('dash-customise', { url: 'dashboard', hl: ['Customise'] })
await fig('gs-quick', { url: 'getting-started' })
await fig('items-new-btn', { url: 'items', hl: ['New'] })
await fig('items-new-fields', { url: 'items/new', hl: ['Name', 'Item type'] })
await fig('items-new-price', { url: 'items/new', hl: ['Location', 'Rate card'] })
await fig('items-new-save', { url: 'items/new', hl: ['Show on website', 'Save'] })
await fig('units-new-btn', { url: 'units', hl: ['New'] })
await fig('units-new-fields', { url: 'units/new', hl: ['Name', 'Item', 'Location'] })
await fig('cust-search', { url: 'customers', hl: ['New'] })
await fig('cust-new-fields', { url: 'customers/new' })
await fig('avail-dates', { url: 'availability', hl: ['From', 'To'] })
await fig('avail-filters', { url: 'availability', hl: ['Type', 'Location', 'Qty'] })
await fillBooking(1); await fig('book-new-customer', { hl: ['Customer'] })
await fillBooking(3); await fig('book-new-dates', { hl: ['Item type', 'From', 'To'] })
await fillBooking(3); await fig('book-new-item', { hl: ['Items'] })
await fillBooking(4); await fig('book-new-price', { size: [1560, 1050] })
await fillBooking(4); await fig('book-new-filled', { full: true })
await fillBooking(4); await fig('booking-new-filled', { full: true })
await fig('cal-views', { url: 'calendar', hl: ['Week', 'Month', 'Today'] })
await fig('cal-legend', { url: 'calendar' })
await fig('cal-new', { url: 'calendar', hl: ['New'] })
await fig('cal-filters', { url: 'calendar', hl: ['Location', 'Type'], size: [1560, 669] })
await fig('hand-find', { url: 'handovers' })
await fig('hand-back', { url: 'handovers' })
await fig('help-search', { url: 'help' })
await fig('help-tour', { url: 'help' })
// Booking detail: a hold and a confirmed one
if (omar) {
  const d = `bookings/${omar}`
  await fig('booking-detail-hold', { url: d, full: true })
  await fig('bd-hold', { url: d, hl: ['Confirm', 'Release hold'] })
  await fig('bd-confirm', { url: d, hl: ['Confirm'] })
  await fig('bd-release', { url: d, hl: ['Release hold'] })
  await fig('bd-cancel', { url: d })
}
if (sara) {
  const d = `bookings/${sara}`
  await fig('booking-detail', { url: d, full: true })
  await fig('bd-full', { url: d, full: true })
  await fig('bd-top', { url: d })
  await fig('bd-invoice-btn', { url: d, hl: ['Create invoice'] })
  await fig('bd-tabs', { url: d, size: [1875, 1050] })
  await fig('bd-summary', { url: d, size: [1560, 797] })
  await fig('bd-deposit-tab', { url: d, prep: async () => { await page.getByText('Deposit', { exact: false }).first().click().catch(() => {}); await settle() } })
}
await browser.close()
