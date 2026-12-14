// Regenerates the figures of the manual (website/public/figures) from a running demo site.
// Prepare: seed the sample data (frappe_rental.services.setup.sample_data.seed_demo), serve the site, then
//   cd e2e && BASE_URL=http://127.0.0.1:8000 node ../scripts/manual_shots.js      (or: scripts/cloud-bench.sh manual 16)
// Screenshots are always of the English UI.
const { chromium } = require('/home/claude/Frappe-Rental/e2e/node_modules/playwright')
const fs = require('node:fs')
const path = require('node:path')

const BASE = process.env.BASE_URL || 'http://127.0.0.1:8000'
const OUT = process.env.FIGURES_DIR || path.resolve(__dirname, '../website/public/figures')
const stamp = (d) => new Date(Date.now() + d * 864e5).toISOString().slice(0, 10)

;(async () => {
  fs.mkdirSync(OUT, { recursive: true })
  const browser = await chromium.launch({ executablePath: process.env.PW_CHROMIUM || undefined })
  const page = await (await browser.newContext({ viewport: { width: 1280, height: 800 }, locale: 'en-US' })).newPage()
  const shot = (name) => page.screenshot({ path: path.join(OUT, `${name}.png`) })
  await page.request.post(`${BASE}/api/method/login`, { data: { usr: 'Administrator', pwd: process.env.ADMIN_PASSWORD || 'admin' } })
  await page.request.post(`${BASE}/api/method/frappe.client.set_value`, { data: { doctype: 'User', name: 'Administrator', fieldname: 'language', value: 'en' } }).catch(() => {})
  const go = async (p, title) => {
    await page.goto(`${BASE}/rental${p}`)
    await page.getByTestId('page-title').waitFor()
    if (title) await page.getByText(title).first().waitFor()
    await page.waitForTimeout(400)
  }
  for (const [p, name] of [['/', 'today'], ['/calendar', 'calendar'], ['/availability', 'availability'], ['/orders', 'orders'],
    ['/handover', 'handover'], ['/visits', 'visits'], ['/inbox', 'inbox'], ['/catalogue', 'catalogue'], ['/reports', 'reports'], ['/settings', 'settings']]) {
    await go(p)
    await shot(name)
  }
  // New booking, three steps
  await go('/book')
  await page.getByTestId('bk-customer').fill('Sample')
  await page.getByRole('listbox').getByRole('option', { name: 'Sample Customer' }).first().click()
  await page.getByTestId('bk-type').selectOption('Hall')
  await page.getByTestId('bk-item').selectOption({ label: 'Main hall' }).catch(async () => {
    const opts = await page.getByTestId('bk-item').locator('option').allTextContents()
    const idx = opts.findIndex((o) => o.includes('Main'))
    await page.getByTestId('bk-item').selectOption({ index: Math.max(idx, 1) })
  })
  await shot('book-1')
  await page.getByTestId('bk-next').click()
  await page.getByTestId('bk-start').fill(`${stamp(3)}T18:00`)
  await page.getByTestId('bk-end').fill(`${stamp(3)}T22:00`)
  await shot('book-2')
  await page.getByTestId('bk-check').click()
  await page.getByTestId('bk-summary').waitFor()
  await shot('book-3')
  await page.getByTestId('bk-confirm').click()
  await page.getByTestId('status').waitFor()
  await shot('order')
  await browser.close()
  console.log('Figures written to', OUT)
})()
