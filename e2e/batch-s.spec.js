// Batch S screens: webhooks (F146, F147), approvals (F175), time requests (F005), booking messages (F080), branding (F088).
import { expect, test } from './fixtures.js'

const MAJOR = process.env.FRAPPE_MAJOR || 'dev'
const shot = (page, name) => page.screenshot({ path: `screens/${name}-${MAJOR}.png`, fullPage: true })

test('webhooks page lists endpoints, catalogue and the delivery log', async ({ page }) => {
  const errors = []
  page.on('pageerror', (e) => errors.push(e.message))
  await page.goto('/rental/webhooks')
  await expect(page.getByTestId('wh-row').first()).toContainText('E2E Zapier')
  await expect(page.getByTestId('wh-delivery').first()).toContainText('Failed')
  await page.getByTestId('wh-catalogue').locator('summary').click()
  await expect(page.getByTestId('wh-error')).toHaveCount(0)
  await shot(page, 'webhooks-f147')
  expect(errors).toEqual([])
})

test('approvals: ask, then approve', async ({ page }) => {
  await page.goto('/rental/approvals')
  await expect(page.getByTestId('ap-row').first()).toContainText('plumbing')
  await shot(page, 'approvals-f175')
  await page.getByTestId('ap-approve').first().click()
  await expect(page.getByTestId('ap-error')).toHaveCount(0)
})

test('time requests: approve with a fee', async ({ page }) => {
  await page.goto('/rental/time-requests')
  const row = page.getByTestId('tq-row').filter({ hasText: 'flight' }).first()
  await expect(row).toBeVisible()
  await shot(page, 'time-requests-f005')
  await row.getByTestId('tq-fee').locator('input').fill('15')
  await row.getByTestId('tq-approve').click()
  await expect(page.getByTestId('tq-error')).toHaveCount(0)
})

test('booking messages tab and branding settings', async ({ page }) => {
  const res = await page.request.get('/api/resource/Rental Booking', { params: { filters: JSON.stringify([['from_datetime', '>=', '2028-03-01']]), limit: 1 } })
  const name = (await res.json()).data[0].name
  await page.goto(`/rental/bookings/${name}`)
  await page.getByRole('button', { name: 'Messages' }).click()
  await expect(page.getByTestId('msg-row').first()).toContainText('park')
  await page.getByTestId('msg-body').locator('textarea').fill('Yes, spot 4 is yours.')
  await page.getByTestId('msg-send').click()
  await expect(page.getByTestId('msg-row')).toHaveCount(2)
  await shot(page, 'booking-messages-f080')

  await page.goto('/rental/settings')
  await page.getByTestId('st-brand-name').locator('input').fill('Harbor Rentals')
  await page.getByTestId('st-brand-color').locator('input').fill('#0f766e')
  await page.getByTestId('st-save-brand').click()
  await expect(page.getByTestId('st-message')).toContainText('Saved')
  await page.reload()
  await expect(page.getByTestId('brand-name')).toHaveText('Harbor Rentals')
  await shot(page, 'branding-f088')
  // put the default look back so other specs see "Rental"
  await page.getByTestId('st-brand-name').locator('input').fill('')
  await page.getByTestId('st-brand-color').locator('input').fill('')
  await page.getByTestId('st-save-brand').click()
  await expect(page.getByTestId('st-message')).toContainText('Saved')
})
