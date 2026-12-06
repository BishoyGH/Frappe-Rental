// Batch Z screens: offline handover and retry banner (F108, F159), custom dashboard (F138), template gallery (F215),
// booking widget (F079), tour and tooltips (F212), biometric lock (F167), NFC button, settings "This device".
import { expect, test } from './fixtures.js'

const MAJOR = process.env.FRAPPE_MAJOR || 'dev'
const shot = (page, name) => page.screenshot({ path: `screens/${name}-${MAJOR}.png`, fullPage: true })

async function heldBooking(api, month) {
  const [item] = await api('booking.search_link', { doctype: 'Rental Item', txt: 'E2E Kit' })
  const [customer] = await api('booking.search_link', { doctype: 'Customer', txt: 'E2E Customer' })
  const year = 2100 + Math.floor(Math.random() * 800)
  const held = await api('booking.create', {
    booking: JSON.stringify({
      customer: customer.value,
      rental_type: 'E2E Kit Type',
      from_datetime: `${year}-${month}-03 10:00`,
      to_datetime: `${year}-${month}-05 10:00`,
      lines: [{ rental_item: item.value }],
    }),
    hold: 1,
  })
  await api('booking.confirm', { name: held.name })
  return held.name
}

test('handover offline: saved on the device, sent when back online', async ({ page, api, context }) => {
  const errors = []
  page.on('pageerror', (e) => errors.push(e.message))
  const name = await heldBooking(api, '08')
  await page.goto('/rental/handovers')
  await page.getByTestId('ho-scan').locator('input').or(page.locator('input[data-testid="ho-scan"]')).first().fill(name)
  await page.getByTestId('ho-find').click()
  await expect(page.getByTestId('ho-step')).toHaveText('Check-out')
  await context.setOffline(true)
  await page.evaluate(() => window.dispatchEvent(new Event('offline')))
  await expect(page.getByTestId('offline-banner')).toBeVisible()
  await page.getByRole('button', { name: 'Pick all' }).click()
  await page.getByTestId('ho-submit').click()
  await expect(page.getByTestId('ho-message')).toContainText('Saved on this device')
  await expect(page.getByTestId('offline-count')).toHaveText('1 waiting')
  await shot(page, 'handover-offline-f159')
  await context.setOffline(false)
  await page.evaluate(() => window.dispatchEvent(new Event('online')))
  await expect(page.getByTestId('offline-count')).toHaveCount(0, { timeout: 15000 })
  const res = await page.request.get('/api/resource/Rental Booking/' + name)
  expect((await res.json()).data.status).toBe('Checked Out')
  expect(errors).toEqual([])
})

test('dashboard: customise, hide a tile, save', async ({ page }) => {
  await page.goto('/rental/dashboard')
  await expect(page.getByTestId('dash-grid')).toBeVisible()
  await page.getByTestId('dash-customise').click()
  await page.getByTestId('hide-kpi_revenue').click()
  await page.getByRole('button', { name: 'Move later' }).first().click()
  await shot(page, 'dashboard-customise-f138')
  await page.getByTestId('dash-save').click()
  await expect(page.getByTestId('dash-message')).toBeVisible()
  await expect(page.getByTestId('tile-kpi_revenue')).toHaveCount(0)
  await shot(page, 'dashboard-saved-f138')
  await page.getByTestId('dash-customise').click()
  await page.getByTestId('dash-reset').click()
  await expect(page.getByTestId('tile-kpi_revenue')).toBeVisible()
})

test('template gallery', async ({ page }) => {
  await page.goto('/rental/template-gallery')
  await expect(page.getByTestId('gallery-hotel')).toBeVisible()
  await expect(page.getByTestId('gallery-cars')).toBeVisible()
  await expect(page.getByTestId('gallery-studio')).toBeVisible()
  await shot(page, 'template-gallery-f215')
  await page.getByTestId('gallery-use-studio').click()
  await expect(page.getByTestId('gallery-message')).toBeVisible()
})

test('booking widget page and embed route', async ({ page }) => {
  await page.goto('/rental/booking-widget')
  await expect(page.getByTestId('widget-script')).toHaveValue(/rental_embed\.js/)
  await page.getByTestId('widget-origins').fill('https://www.example.com')
  await page.getByTestId('widget-save').click()
  await expect(page.getByTestId('widget-message')).toBeVisible()
  await expect(page.frameLocator('[data-testid=widget-preview]').getByTestId('book-flow')).toBeVisible()
  await shot(page, 'booking-widget-f079')
  const res = await page.request.get('/rental/embed')
  expect(res.headers()['content-security-policy']).toContain('https://www.example.com')
  expect(res.headers()['x-frame-options']).toBeUndefined()
})

test('product tour on a new browser, and tooltips', async ({ page }) => {
  await page.addInitScript(() => {
    Object.defineProperty(navigator, 'webdriver', { get: () => false })
    localStorage.removeItem('rental-tour-done')
  })
  await page.goto('/rental/dashboard')
  await expect(page.getByTestId('tour')).toBeVisible()
  await expect(page.getByTestId('tour-count')).toHaveText('Step 1 of 5')
  await shot(page, 'product-tour-f212')
  await page.getByTestId('tour-next').click()
  await expect(page.getByTestId('tour-count')).toHaveText('Step 2 of 5')
  await page.getByTestId('tour-skip').click()
  await expect(page.getByTestId('tour')).toHaveCount(0)
  await page.getByTestId('tip').first().hover()
  await expect(page.getByTestId('tip-text')).toBeVisible()
})

test('biometric lock screen and settings', async ({ page }) => {
  await page.goto('/rental/settings')
  await expect(page.getByTestId('st-device')).toBeVisible()
  await shot(page, 'settings-this-device-f167')
  await page.evaluate(() => localStorage.setItem('rental-biolock', 'AAAA'))
  await page.reload()
  await expect(page.getByTestId('lock-screen')).toBeVisible()
  await shot(page, 'lock-screen-f167')
  await page.getByText('Turn the lock off').click()
  await expect(page.getByTestId('lock-screen')).toHaveCount(0)
})
