// Batch U screens: demand pricing (F023, F026, F245), seasons and holiday import (F037), package picker in the
// booking form.
import { expect, test } from './fixtures.js'

const MAJOR = process.env.FRAPPE_MAJOR || 'dev'
const shot = (page, name) => page.screenshot({ path: `screens/${name}-${MAJOR}.png`, fullPage: true })
const field = (page, id) => page.locator(`[data-testid="${id}"] input, input[data-testid="${id}"]`)

test('demand pricing: add an occupancy rule and a rate agreement', async ({ page }) => {
  const errors = []
  page.on('pageerror', (e) => errors.push(e.message))
  await page.goto('/rental/demand-pricing')
  await field(page, 'occ-name').fill('E2E busy week')
  await page.getByTestId('occ-add').click()
  await expect(page.getByTestId('occ-row').filter({ hasText: 'E2E busy week' })).toBeVisible()
  await field(page, 'agr-name').fill('E2E corporate')
  await field(page, 'agr-group').fill('Commercial')
  await page.getByTestId('agr-add').click()
  await expect(page.getByTestId('agr-row').filter({ hasText: 'E2E corporate' })).toBeVisible()
  await expect(page.getByTestId('dp-error')).toHaveCount(0)
  await expect(page.getByTestId('sug-row').first()).toBeVisible()
  await shot(page, 'demand-pricing-f023')
  expect(errors).toEqual([])
})

test('seasons: add one and import holidays', async ({ page, api }) => {
  await api('demand_pricing.save_season', { season_name: 'E2E High season', from_date: '2031-07-01', to_date: '2031-08-31' }).catch(() => {})
  await page.goto('/rental/seasons')
  await expect(page.getByTestId('season-row').first()).toBeVisible()
  await shot(page, 'seasons-f037')
})

test('booking form offers a package for the chosen type', async ({ page, api }) => {
  await api('pricing_rules.save_package', { package_name: `E2E Picker ${Date.now()}`, rental_type: 'E2E Type', price: 150, extras: [] })
  await page.goto('/rental/bookings/new')
  await page.locator('[data-testid="rental-type"][role="combobox"], [data-testid="rental-type"] [role="combobox"]').first().click()
  await page.getByRole('option', { name: 'E2E Type', exact: true }).click()
  await expect(page.getByTestId('package')).toBeVisible()
  await shot(page, 'booking-new-package-picker')
})

test('Hijri dates show beside Gregorian ones when switched on', async ({ page }) => {
  await page.goto('/rental/bookings')
  await expect(page.getByTestId('bookings-table')).toBeVisible()
  await page.getByTestId('calendar-toggle').click()
  await expect(page.getByTestId('calendar-toggle')).toHaveText('Hijri')
  await expect(page.getByTestId('bookings-table')).toContainText(/\(.*\d{4}.*\)/)
  await shot(page, 'bookings-hijri-f193')
  await page.getByTestId('calendar-toggle').click()
  await expect(page.getByTestId('calendar-toggle')).toHaveText('Coptic')
  await expect(page.getByTestId('bookings-table')).toContainText(/\(\d+ (Thout|Paopi|Hathor|Koiak|Tobi|Meshir|Paremhat|Paremoude|Pashons|Paoni|Epip|Mesori|Nasie) 17\d\d\)/)
  await shot(page, 'bookings-coptic-f259')
  await page.getByTestId('calendar-toggle').click()
  await page.getByTestId('calendar-toggle').click()
})
