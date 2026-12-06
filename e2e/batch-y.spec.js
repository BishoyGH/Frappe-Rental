// Batch Y screens: split stay and item swap (F014, F046), payers (F047), signed contract check (F176), spare parts
// (F221), staff load (F155), rate rules, and the parts list on the booking.
import { expect, test } from './fixtures.js'

const MAJOR = process.env.FRAPPE_MAJOR || 'dev'
const shot = (page, name) => page.screenshot({ path: `screens/${name}-${MAJOR}.png`, fullPage: true })
const field = (page, id) => page.locator(`[data-testid="${id}"] input, input[data-testid="${id}"]`)

async function stayBooking(page) {
  const res = await page.request.get('/api/resource/Rental Booking', {
    params: { filters: JSON.stringify([['rental_type', '=', 'E2E Stay']]), fields: JSON.stringify(['name']), limit_page_length: 1 },
  })
  return (await res.json()).data[0].name
}

test('booking changes: move the guest, then upgrade', async ({ page }) => {
  const errors = []
  page.on('pageerror', (e) => errors.push(e.message))
  const name = await stayBooking(page)
  await page.goto(`/rental/bookings/${name}`)
  await page.getByRole('button', { name: 'Changes' }).click()
  await expect(page.getByTestId('changes-tab')).toBeVisible()
  await field(page, 'move-unit').fill('E2E Suite 2')
  await shot(page, 'booking-changes-f014')
  expect(errors).toEqual([])
})

test('booking payers tab', async ({ page }) => {
  const name = await stayBooking(page)
  await page.goto(`/rental/bookings/${name}`)
  await page.getByRole('button', { name: 'Payers' }).click()
  await expect(page.getByTestId('payers-tab')).toBeVisible()
  await page.getByTestId('payer-add').click()
  await shot(page, 'booking-payers-f047')
})

test('booking parts tab', async ({ page }) => {
  const name = await stayBooking(page)
  await page.goto(`/rental/bookings/${name}`)
  await page.getByRole('button', { name: 'Parts' }).click()
  await expect(page.getByTestId('parts-tab')).toBeVisible()
  await shot(page, 'booking-parts-x')
})

test('verify a signed contract', async ({ page }) => {
  const res = await page.request.get('/api/resource/Rental Contract', {
    params: { filters: JSON.stringify([['signed_by', '=', 'Verify Jane']]), fields: JSON.stringify(['name']), limit_page_length: 1 },
  })
  const name = (await res.json()).data[0].name
  await page.goto(`/rental/verify/${name}/e2e-verify-code`)
  await expect(page.getByTestId('vc-valid')).toBeVisible()
  await expect(page.getByTestId('vc-signer')).toHaveText('Verify Jane')
  await shot(page, 'verify-contract-f176')
  await page.goto(`/rental/verify/${name}/wrong`)
  await expect(page.getByTestId('vc-invalid')).toBeVisible()
})

test('spare parts page', async ({ page }) => {
  await page.goto('/rental/spare-parts')
  await expect(page.getByTestId('sp-row').first()).toContainText('E2E Brake pad')
  await expect(page.getByTestId('page-hint')).toBeVisible()
  await shot(page, 'spare-parts-f221')
})

test('staff load page', async ({ page }) => {
  await page.goto('/rental/staff-load')
  await expect(page.getByTestId('sl-day').first()).toBeVisible()
  await field(page, 'sl-from').fill('2028-05-08')
  await page.getByRole('button', { name: 'Refresh' }).click()
  await expect(page.getByTestId('sl-day').first()).toContainText('May 8')
  await shot(page, 'staff-load-f155')
})

test('rate rules page', async ({ page }) => {
  await page.goto('/rental/rate-rules')
  await expect(page.getByTestId('rate-rules')).toBeVisible()
  await shot(page, 'rate-rules-x')
})
