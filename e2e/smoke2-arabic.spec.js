import { expect, test } from '@playwright/test'
import fs from 'node:fs'

// Runs after smoke.spec.js (its seed data fills the screens). R070: every screen in Arabic. The page is right to left, the title is translated, nothing scrolls sideways,
// and a screenshot of each screen is kept. The user's language is put back at the end.
const ADMIN_PASSWORD = process.env.ADMIN_PASSWORD || 'admin'
const SHOTS = process.env.SCREENS_DIR || 'screens'
const MAJOR = process.env.FRAPPE_MAJOR || 'x'
const SCREENS = [
  ['/', 'today'],
  ['/calendar', 'calendar'],
  ['/availability', 'availability'],
  ['/book', 'book'],
  ['/orders', 'orders'],
  ['/handover', 'handover'],
  ['/inbox', 'inbox'],
  ['/visits', 'visits'],
  ['/catalogue', 'catalogue'],
  ['/reports', 'reports'],
  ['/settings', 'settings'],
]

test.describe.configure({ mode: 'serial' })

async function setLanguage(request, language) {
  const res = await request.put('/api/resource/User/Administrator', { data: { language } })
  expect(res.ok(), await res.text()).toBeTruthy()
}

test.describe('Arabic', () => {
  test.beforeAll(async ({ playwright }) => {
    const request = await playwright.request.newContext({ baseURL: process.env.BASE_URL || 'http://127.0.0.1:8000' })
    await request.post('/api/method/login', { data: { usr: 'Administrator', pwd: ADMIN_PASSWORD } })
    await setLanguage(request, 'ar')
    await request.dispose()
  })
  test.afterAll(async ({ playwright }) => {
    const request = await playwright.request.newContext({ baseURL: process.env.BASE_URL || 'http://127.0.0.1:8000' })
    await request.post('/api/method/login', { data: { usr: 'Administrator', pwd: ADMIN_PASSWORD } })
    await setLanguage(request, 'en')
    await request.dispose()
  })

  for (const [path, name] of SCREENS) {
    test(`screen ${name} is right to left and translated`, async ({ page }) => {
      const errors = []
      page.on('pageerror', (e) => errors.push(e.message))
      await page.request.post('/api/method/login', { data: { usr: 'Administrator', pwd: ADMIN_PASSWORD } })
      await page.goto(`/rental${path}`)
      await expect(page.getByTestId('page-title')).toBeVisible()
      await expect(page.locator('html')).toHaveAttribute('dir', 'rtl')
      const title = (await page.getByTestId('page-title').innerText()).trim()
      expect(title, 'title is still English').toMatch(/[؀-ۿ]/)
      const overflow = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth)
      expect(overflow, 'page scrolls sideways').toBeLessThanOrEqual(1)
      // the sidebar sits on the right in a right to left page
      const box = await page.getByTestId('sidebar').boundingBox()
      expect(box.x + box.width / 2).toBeGreaterThan(page.viewportSize().width / 2)
      const menu = await page.getByTestId('sidebar').getByRole('link').allInnerTexts()
      const english = menu.concat(await page.getByTestId('sidebar').locator('button:not([data-testid="user-menu-button"])').allInnerTexts()).filter((t) => /[A-Za-z]{2}/.test(t))
      expect(english, 'untranslated menu text').toEqual([])
      await page.waitForTimeout(300)
      fs.mkdirSync(SHOTS, { recursive: true })
      await page.screenshot({ path: `${SHOTS}/ar-${name}-r7-${MAJOR}.png`, fullPage: true })
      expect(errors).toEqual([])
    })
  }
})
