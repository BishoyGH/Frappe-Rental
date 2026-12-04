// Batch T screens: pricing rules (F029, F030), calendar zoom and grouping (F095), low-bandwidth mode (F168),
// plain-language booking form (F200), touch signature pad (F161).
import { expect, test } from './fixtures.js'

const MAJOR = process.env.FRAPPE_MAJOR || 'dev'
const shot = (page, name) => page.screenshot({ path: `screens/${name}-${MAJOR}.png`, fullPage: true })
const field = (page, id) => page.locator(`[data-testid="${id}"] input, input[data-testid="${id}"]`)

test('pricing rules: add a tax rule and a package', async ({ page }) => {
  const errors = []
  page.on('pageerror', (e) => errors.push(e.message))
  await page.goto('/rental/pricing-rules')
  await field(page, 'tax-name').fill('E2E VAT exempt')
  await field(page, 'tax-group').fill('Individual')
  await page.getByTestId('tax-add').click()
  await expect(page.getByTestId('tax-row').filter({ hasText: 'E2E VAT exempt' })).toBeVisible()
  await expect(page.getByTestId('pr-error')).toHaveCount(0)

  await field(page, 'pkg-name').fill('E2E Weekend kit')
  await page.locator('[data-testid="pkg-type"][role="combobox"], [data-testid="pkg-type"] [role="combobox"]').first().click()
  await page.getByRole('option', { name: 'E2E Shop Type', exact: true }).click()
  await field(page, 'pkg-price').fill('120')
  await page.getByTestId('pkg-add').click()
  await expect(page.getByTestId('pkg-row').filter({ hasText: 'E2E Weekend kit' })).toBeVisible()
  await shot(page, 'pricing-rules-f030')
  expect(errors).toEqual([])
})

test('calendar: week zoom and group by location', async ({ page }) => {
  await page.goto('/rental/calendar')
  await expect(page.getByTestId('cal-row').first()).toBeVisible()
  await page.getByTestId('cal-zoom-7').click()
  await expect(page.getByTestId('timeline').locator('[data-testid="cal-cell"]').first()).toBeVisible()
  await page.getByTestId('cal-group').check()
  await expect(page.getByTestId('cal-group-header').first()).toBeVisible()
  await shot(page, 'calendar-week-grouped-f095')
  await page.getByTestId('cal-zoom-30').click()
  await expect(page.getByTestId('cal-row').first()).toBeVisible()
  await shot(page, 'calendar-month-f095')
})

test('low-bandwidth mode hides decoration and the public catalogue drops photos', async ({ page }) => {
  await page.goto('/rental/bookings')
  await page.getByTestId('lowdata-toggle').click()
  await expect(page.locator('html')).toHaveClass(/low-data/)
  await shot(page, 'low-bandwidth-f168')
  await page.getByTestId('lowdata-toggle').click()
  await page.goto('/rentals?lite=1')
  await expect(page.getByTestId('rentals-lite')).toContainText('full version')
  await expect(page.locator('[data-testid="rentals-card"] img')).toHaveCount(0)
  await shot(page, 'public-catalogue-lite-f168')
})

test('plain-language mode on the booking form', async ({ page }) => {
  const res = await page.request.get('/api/method/frappe_rental.api.public.items', { params: { rental_type: 'E2E Shop Type' } })
  const bike = (await res.json()).message.items.find((i) => i.item_name === 'E2E Bike').name
  await page.goto(`/rental/book?item=${encodeURIComponent(bike)}`)
  await expect(page.getByTestId('plain-dates')).toBeHidden()
  await page.getByTestId('book-plain-toggle').locator('input').check()
  await expect(page.getByTestId('plain-dates')).toBeVisible()
  await shot(page, 'book-plain-language-f200')
  await page.getByTestId('book-plain-toggle').locator('input').uncheck()
})

test('signature pad draws on touch and signs a contract', async ({ browser }) => {
  const ctx = await browser.newContext({ hasTouch: true, isMobile: true, viewport: { width: 390, height: 844 } })
  const page = await ctx.newPage()
  await page.route('**/socket.io/**', (route) => route.abort())
  const login = await page.request.post('/api/method/login', { data: { usr: 'e2e-returning@example.com', pwd: 'E2e-Returning-1' } })
  expect(login.ok()).toBeTruthy()
  await page.goto('/rental/my-contracts')
  await page.locator('a[href*="/rental/my-contracts/"]').first().click()
  await field(page, 'mc-signer').fill('Robin Returning')
  await page.getByTestId('mc-draw').check()
  const canvas = page.getByTestId('sig-canvas')
  await expect(canvas).toBeVisible()
  const box = await canvas.boundingBox()
  await page.mouse.move(box.x + 30, box.y + 80)
  await page.mouse.down()
  for (let i = 1; i <= 12; i++) await page.mouse.move(box.x + 30 + i * 20, box.y + 80 + Math.sin(i) * 30)
  await page.mouse.up()
  await expect(page.getByText('Looks good')).toBeVisible()
  await page.screenshot({ path: `screens/signature-pad-f161-${MAJOR}.png`, fullPage: true })
  await page.getByTestId('mc-sign-btn').click()
  await expect(page.getByTestId('mc-signed')).toBeVisible()
  await ctx.close()
})
