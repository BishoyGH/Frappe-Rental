// F328: opens EVERY sidebar screen (read from frontend/src/nav.js, so a new screen is covered without editing this file),
// fails on page errors, failed API calls (5xx) and an empty shell, and saves a screenshot per screen.
// Screens go to e2e/screens/smoke-<slug>-<frappe major>.png; copy them to screens/ with `scripts/cloud-bench.sh shots`.
import { pages } from '../frontend/src/nav.js'
import { expect, test } from './fixtures.js'

const MAJOR = process.env.FRAPPE_MAJOR || 'dev'
const slug = (label) => label.toLowerCase().replace(/\s+/g, '-')

for (const p of pages) {
  test(`smoke: ${p.label}`, async ({ page }) => {
    const errors = []
    page.on('pageerror', (e) => errors.push(e.message))
    page.on('response', (r) => {
      if (r.status() >= 500 && r.url().includes('/api/')) errors.push(`${r.status()} ${r.url()}`)
    })
    await page.goto(`/rental/${slug(p.label)}`)
    await page.waitForLoadState('networkidle')
    await expect(page.getByTestId('page-title')).toBeVisible()
    await expect(page.locator('#app')).not.toBeEmpty()
    await page.screenshot({ path: `screens/smoke-${slug(p.label)}-${MAJOR}.png`, fullPage: true })
    expect(errors).toEqual([])
  })
}
