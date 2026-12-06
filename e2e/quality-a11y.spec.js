// Named quality-* so it runs after batch-x: its keyboard booking adds a booking that batch-x would otherwise pick first.
// Accessibility audit (F195) and keyboard-only booking flow (F197).
//  - Every control on the main staff and customer screens has an accessible name; the page has a language, one h1,
//    a main landmark, a navigation landmark and a skip link that works.
//  - A customer books an item using only the keyboard (Tab, Shift+Tab, Space, Enter, typing), with no keyboard trap.
// Re-runnable: it creates one new booking per run.
import { expect, test } from '@playwright/test'
import { test as staff } from './fixtures.js'

const day = (n) => new Date(Date.now() + n * 86400000)

// Controls without a name, as a screen reader would announce them.
const unnamed = (page) =>
  page.evaluate(() => {
    const visible = (el) => !!(el.offsetWidth || el.offsetHeight || el.getClientRects().length)
    const nameOf = (el) => {
      const labelled = el.getAttribute('aria-labelledby')
      if (labelled) return labelled.split(' ').map((id) => document.getElementById(id)?.textContent || '').join(' ').trim()
      if (el.getAttribute('aria-label')) return el.getAttribute('aria-label').trim()
      if (el.labels && el.labels.length) return [...el.labels].map((l) => l.textContent).join(' ').trim()
      if (el.closest('label')) return el.closest('label').textContent.trim()
      return (el.innerText || el.getAttribute('title') || el.getAttribute('alt') || el.getAttribute('placeholder') || '').trim()
    }
    return [...document.querySelectorAll('button, a[href], input:not([type=hidden]), select, textarea, [role=button], [role=option]')]
      .filter(visible)
      .filter((el) => !nameOf(el))
      .map((el) => `${el.tagName.toLowerCase()}${el.getAttribute('data-testid') ? `[${el.getAttribute('data-testid')}]` : ''}`)
  })

const STAFF_SCREENS = ['bookings', 'calendar', 'availability', 'handovers', 'contracts', 'quotes', 'items', 'units', 'customers', 'settings', 'dashboard', 'help']

staff('staff screens: names, landmarks and heading', async ({ page }) => {
  await page.addInitScript(() => localStorage.setItem('rental-tour-done', '1'))
  for (const screen of STAFF_SCREENS) {
    await page.goto(`/rental/${screen}`)
    await expect(page.getByTestId('page-title'), screen).toBeVisible()
    await page.waitForLoadState('networkidle')
    expect(await page.locator('html').getAttribute('lang'), `${screen} lang`).toBeTruthy()
    await expect(page.locator('h1'), `${screen} h1`).toHaveCount(1)
    await expect(page.getByRole('main'), `${screen} main`).toHaveCount(1)
    await expect(page.getByRole('navigation', { name: 'Main menu' }), `${screen} nav`).toBeVisible()
    expect(await unnamed(page), `${screen}: controls without a name`).toEqual([])
  }
})

staff('skip link and focus move to the page after navigating', async ({ page }) => {
  await page.addInitScript(() => localStorage.setItem('rental-tour-done', '1'))
  await page.goto('/rental/bookings')
  await page.keyboard.press('Tab')
  const skip = page.getByTestId('skip-link')
  await expect(skip).toBeFocused()
  await expect(skip).toBeVisible()
  await page.keyboard.press('Enter')
  await expect(page.locator('#main')).toBeFocused()
  await page.getByRole('navigation', { name: 'Main menu' }).getByRole('link', { name: 'Calendar', exact: true }).click()
  await expect(page.getByTestId('page-title')).toHaveText('Calendar')
  await expect(page.locator('#main')).toBeFocused()
  await expect(page.getByRole('link', { name: 'Calendar', exact: true }).first()).toHaveAttribute('aria-current', 'page')
})

// Tab until the element with this test id (or its input) has focus. Fails on a keyboard trap or a missing control.
async function tabTo(page, testid, max = 60) {
  const sel = `[data-testid="${testid}"], [data-testid="${testid}"] input, [data-testid="${testid}"] button`
  for (let i = 0; i < max; i++) {
    await page.keyboard.press('Tab')
    const hit = await page.evaluate((s) => {
      const a = document.activeElement
      return !!a && (a.matches(s) || !!a.closest(s.split(',')[0]))
    }, sel)
    if (hit) return
  }
  throw new Error(`Tab never reached ${testid} in ${max} presses`)
}

// Chromium's date-time field takes its segments typed in order (en-US: month, day, year, hour, minute, AM or PM).
// The year segment is six digits wide, so it needs an arrow key to move on.
async function typeDateTime(page, d, hour12, ampm) {
  const mm = String(d.getUTCMonth() + 1).padStart(2, '0')
  const dd = String(d.getUTCDate()).padStart(2, '0')
  await page.keyboard.type(`${mm}${dd}${d.getUTCFullYear()}`)
  await page.keyboard.press('ArrowRight')
  await page.keyboard.type(`${String(hour12).padStart(2, '0')}00${ampm}`)
}

test('book an item with the keyboard only', async ({ page }) => {
  await page.route('**/socket.io/**', (route) => route.abort())
  await page.addInitScript(() => localStorage.setItem('rental-tour-done', '1'))
  const res = await page.request.get('/api/method/frappe_rental.api.public.items', { params: { rental_type: 'E2E Shop Type' } })
  const bike = (await res.json()).message.items.find((i) => i.item_name === 'E2E Bike').name
  await page.request.post('/api/method/login', { data: { usr: 'e2e-returning@example.com', pwd: 'E2e-Returning-1' } })
  const start = day(400 + Math.floor(Math.random() * 300))
  await page.goto(`/rental/book?item=${encodeURIComponent(bike)}`)

  await tabTo(page, 'book-from')
  await typeDateTime(page, start, 10, 'AM')
  await tabTo(page, 'book-to')
  await typeDateTime(page, new Date(start.getTime() + 86400000), 10, 'AM')
  await tabTo(page, 'book-next')
  await page.keyboard.press('Enter')

  // Extras: reach the helmet checkbox and tick it with Space
  await tabTo(page, 'book-extra-E2E Helmet')
  await page.keyboard.press('Space')
  await expect(page.getByTestId('book-extra-E2E Helmet').locator('input')).toBeChecked()
  await tabTo(page, 'book-next')
  await page.keyboard.press('Enter')

  await tabTo(page, 'book-start')
  await page.keyboard.press('Enter')
  await expect(page.getByTestId('book-total')).toContainText('45.00')
  await tabTo(page, 'book-confirm')
  await page.keyboard.press('Enter')
  await expect(page.getByTestId('book-done')).toContainText('is confirmed')
})

test('public booking page: names and landmarks', async ({ page }) => {
  await page.route('**/socket.io/**', (route) => route.abort())
  await page.goto('/rental/book')
  await expect(page.locator('h1')).toHaveCount(1)
  expect(await unnamed(page)).toEqual([])
})
