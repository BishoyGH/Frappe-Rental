// Video walkthrough source (F217). Each test is one short video: it drives the real app and, at every step, saves a
// screenshot and the narration to walkthrough/<id>/steps.json. `python scripts/walkthrough_scripts.py` turns those into
// the narration scripts in website/src/content/docs/videos/ (with timings), so a recording always matches the current screens.
// Re-runnable: the booking flow picks a new date each run. Run: `npx playwright test walkthrough.spec.js`, then the script.
import fs from 'node:fs'
import { expect, test } from '@playwright/test'
import { test as staff } from './fixtures.js'

const OUT = 'walkthrough'
const VIEWPORT = { width: 1100, height: 700 }

function recorder(page, id, title) {
  const dir = `${OUT}/${id}`
  fs.rmSync(dir, { recursive: true, force: true })
  fs.mkdirSync(dir, { recursive: true })
  const steps = []
  return {
    // `show` is what the viewer should look at; `say` is what the narrator reads (plain words, one or two sentences).
    async step(show, say) {
      const n = String(steps.length + 1).padStart(2, '0')
      await page.waitForLoadState('networkidle')
      await page.screenshot({ path: `${dir}/${n}.png` })
      steps.push({ image: `${n}.png`, show, say })
    },
    save() {
      fs.writeFileSync(`${dir}/steps.json`, JSON.stringify({ id, title, steps }, null, 2))
    },
  }
}

const day = (n) => new Date(Date.now() + n * 86400000).toISOString().slice(0, 10)
const field = (page, id) => page.locator(`[data-testid="${id}"] input, input[data-testid="${id}"]`)

staff('walkthrough: find what is free', async ({ page }) => {
  await page.setViewportSize(VIEWPORT)
  const r = recorder(page, 'find-availability', 'Find what is free for a date')
  await page.goto('/rental/availability')
  await r.step('The Availability page', 'Open Availability from the menu. It answers one question: what can I rent on these dates?')
  await expect(page.getByTestId('page-title')).toHaveText('Availability')
  await page.goto('/rental/calendar')
  await r.step('The Calendar page', 'The Calendar shows every unit as a row and every booking as a bar. Free space means free to book.')
  r.save()
})

staff('walkthrough: look up a booking', async ({ page }) => {
  await page.setViewportSize(VIEWPORT)
  const r = recorder(page, 'look-up-booking', 'Look up a booking and see what is due')
  await page.goto('/rental/bookings')
  await expect(page.getByTestId('bookings-table')).toBeVisible()
  await r.step('The Bookings list', 'Bookings lists every booking, newest first. Use the filters at the top to narrow it down.')
  await page.getByTestId('booking-row').first().click()
  await expect(page).toHaveURL(/\/rental\/bookings\/RB-/)
  await r.step('A booking open', 'Click a row to open it. The top shows the status, the customer and the dates.')
  await page.goto('/rental/handovers')
  await r.step('The Handovers page', 'Handovers is the front desk screen. It lists what leaves today and what comes back today.')
  r.save()
})

test('walkthrough: book online as a customer', async ({ page }) => {
  await page.setViewportSize(VIEWPORT)
  await page.route('**/socket.io/**', (route) => route.abort())
  const r = recorder(page, 'book-online', 'Book a rental online')
  const res = await page.request.get('/api/method/frappe_rental.api.public.items', { params: { rental_type: 'E2E Shop Type' } })
  const bike = (await res.json()).message.items.find((i) => i.item_name === 'E2E Bike').name
  const start = 600 + Math.floor(Math.random() * 300)
  await page.goto(`/rental/book?item=${encodeURIComponent(bike)}`)
  await r.step('Step 1, choose dates', 'Pick the day and time you want to start, and the day and time you give it back.')
  await field(page, 'book-from').fill(`${day(start)}T10:00`)
  await field(page, 'book-to').fill(`${day(start + 1)}T10:00`)
  await page.getByTestId('book-next').click()
  await expect(page.getByTestId('book-extra-E2E Helmet')).toBeVisible()
  await r.step('Step 2, extras', 'Tick any extras you want, like a helmet. You can skip this step.')
  await page.getByTestId('book-extra-E2E Helmet').locator('input').check()
  await page.getByTestId('book-next').click()
  await field(page, 'book-name').fill('Gale Guest')
  await field(page, 'book-email').fill(`walkthrough-${Date.now()}@example.com`)
  await r.step('Step 3, your details', 'Tell us who you are. We keep your dates for a short time until you confirm.')
  await page.getByTestId('book-start').click()
  await expect(page.getByTestId('book-total')).toBeVisible()
  await r.step('Step 4, check the price', 'Check the price and the dates. When they look right, confirm.')
  await page.getByTestId('book-confirm').click()
  await expect(page.getByTestId('book-done')).toContainText('is confirmed')
  await r.step('Done', 'That is it. You get an email with the booking, and you can see it any time under My bookings.')
  r.save()
})
