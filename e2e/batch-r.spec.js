// Batch R screens: contract service levels, sites and escalation (F233, F236, F051), provider payouts (F234, F054),
// bulk contracts (F238), deferred revenue (F053), blocks (F013) and the contrast and motion toggles (F196).
import { expect, test } from './fixtures.js'

const MAJOR = process.env.FRAPPE_MAJOR || 'dev'
const shot = (page, name) => page.screenshot({ path: `screens/${name}-${MAJOR}.png`, fullPage: true })

async function openContract(page) {
  const res = await page.request.get('/api/resource/Rental Contract', { params: { filters: JSON.stringify([['sla_credit_percent', '=', 10]]), limit: 1 } })
  const name = (await res.json()).data[0].name
  await page.goto(`/rental/contracts/${name}`)
  return name
}

test('contract: service levels, sites and escalation tabs', async ({ page }) => {
  await openContract(page)
  await page.getByTestId('tab-Service levels').click()
  await expect(page.getByTestId('ct-sla')).toContainText('Breached')
  await expect(page.getByTestId('sla-credit')).toBeVisible()
  await shot(page, 'contract-sla-f233')
  await page.getByTestId('tab-Sites').click()
  await expect(page.getByTestId('ct-sites')).toBeVisible()
  await page.getByTestId('tab-Escalation').click()
  await page.getByTestId('esc-date').fill('2027-01-01')
  await page.getByTestId('esc-preview').click()
  await expect(page.getByTestId('esc-change').first()).toContainText('1030')
  await expect(page.getByTestId('esc-letter')).toBeVisible()
  await shot(page, 'contract-escalation-f051')
})

test('payouts, bulk contracts and deferred revenue render', async ({ page }) => {
  const errors = []
  page.on('pageerror', (e) => errors.push(e.message))
  await page.goto('/rental/provider-payouts')
  await expect(page.getByTestId('payouts')).toBeVisible()
  await expect(page.getByTestId('po-error')).toHaveCount(0)
  await shot(page, 'provider-payouts-f234')
  await page.goto('/rental/bulk-contracts')
  await expect(page.getByTestId('bulk-contracts')).toBeVisible()
  await expect(page.getByTestId('bc-go')).toBeDisabled()
  await shot(page, 'bulk-contracts-f238')
  await page.goto('/rental/deferred-revenue')
  await expect(page.getByTestId('dr-totals')).toBeVisible()
  await shot(page, 'deferred-revenue-f053')
  expect(errors).toEqual([])
})

test('block a unit and remove the block', async ({ page }) => {
  await page.goto('/rental/blocks')
  await expect(page.getByTestId('bl-unit')).toBeVisible()
  await page.getByTestId('bl-unit').click()
  await page.getByRole('option').nth(1).click()
  const from = new Date(Date.now() + 10 * 86400000).toISOString().slice(0, 10)
  await page.getByTestId('bl-from').fill(`${from}T10:00`)
  await page.getByTestId('bl-to').fill(`${from}T18:00`)
  await page.getByTestId('bl-notes').fill('Pump service')
  await page.getByTestId('bl-go').click()
  await expect(page.getByTestId('bl-error')).toHaveCount(0)
  const row = page.getByTestId('bl-row').filter({ hasText: 'Pump service' })
  await expect(row).toHaveCount(1)
  await shot(page, 'blocks-f013')
  await row.getByTestId('bl-remove').click()
  await expect(page.getByTestId('bl-row').filter({ hasText: 'Pump service' })).toHaveCount(0)
})

test('contrast and motion toggles set classes on the page', async ({ page }) => {
  await page.goto('/rental/bookings')
  await page.getByTestId('contrast-toggle').click()
  await expect(page.locator('html')).toHaveClass(/high-contrast/)
  await page.getByTestId('motion-toggle').click()
  await expect(page.locator('html')).toHaveClass(/reduce-motion/)
  await page.reload()
  await expect(page.locator('html')).toHaveClass(/high-contrast/)
})
