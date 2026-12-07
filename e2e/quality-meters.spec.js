// Meters (F269 to F274): usage against the contract allowance, meters list, readings to review, portal section.
import { expect, test } from './fixtures.js'

const MAJOR = process.env.FRAPPE_MAJOR || 'dev'
const shot = (page, name) => page.screenshot({ path: `screens/${name}-${MAJOR}.png`, fullPage: true })

test('meters page: usage bar, meter with history, review queue', async ({ page }) => {
  const errors = []
  page.on('pageerror', (e) => errors.push(e.message))
  await page.goto('/rental/meters')
  await expect(page.getByTestId('page-hint')).toBeVisible()
  const row = page.getByTestId('mt-usage-row').first()
  await expect(row).toBeVisible()
  await expect(row).toContainText('130')
  await shot(page, 'meters-usage-f274')

  await page.getByTestId('mt-tab-meters').click()
  await expect(page.getByTestId('mt-row').first()).toContainText('E2E press hours')
  await page.getByTestId('mt-open').first().click()
  await expect(page.getByTestId('mt-history-row').first()).toBeVisible()
  await shot(page, 'meters-history-f269')

  await page.getByTestId('mt-tab-review').click()
  await expect(page.getByTestId('mt-review-row').first()).toContainText('Lower than the last reading')
  await shot(page, 'meters-review-f273')
  await page.getByTestId('mt-reject').first().click()
  await expect(page.getByTestId('mt-message')).toContainText('rejected')
  expect(errors).toEqual([])
})

test('customer sees meter use against the allowance and sends a reading', async ({ browser }) => {
  const context = await browser.newContext()
  const page = await context.newPage()
  await page.route('**/socket.io/**', (route) => route.abort())
  const res = await page.request.post('/api/method/login', { data: { usr: 'e2e-returning@example.com', pwd: 'E2e-Returning-1' } })
  expect(res.ok()).toBeTruthy()
  await page.goto('/rental/my-contracts')
  await page.locator('a[href*="/rental/my-contracts/"]').first().waitFor()
  const hrefs = await page.locator('a[href*="/rental/my-contracts/"]').evaluateAll((els) => els.map((e) => e.getAttribute('href')))
  let found = false
  for (const href of hrefs) {
    await page.goto(href)
    await page.getByTestId('mc-name').waitFor()
    if (await page.getByTestId('mc-meters').isVisible().catch(() => false)) {
      found = true
      break
    }
  }
  expect(found).toBeTruthy()
  await expect(page.getByTestId('mc-usage')).toContainText('/ 100')
  await expect(page.getByTestId('mc-meter').first()).toContainText('E2E press hours')
  await shot(page, 'my-contract-meters-f274')
  await page.getByTestId('mc-reading').first().fill('1140')
  await page.getByTestId('mc-send-reading').first().click()
  await expect(page.getByTestId('mc-message')).toBeVisible()
})

test('time entry: read the meter in the same step as the hours', async ({ page }) => {
  await page.goto('/rental/time-entry')
  await expect(page.getByTestId('te-totals')).toBeVisible()
  await page.getByTestId('te-booking').click()
  await page.getByRole('option', { name: /RCON-/ }).first().waitFor()
  const n = await page.getByRole('option', { name: /RCON-/ }).count()
  for (let i = 0; i < n; i++) {
    await page.getByRole('option', { name: /RCON-/ }).nth(i).click()
    if (await page.getByTestId('te-meter').first().waitFor({ timeout: 6000 }).then(() => true, () => false)) break
    await page.getByTestId('te-booking').click()
  }
  await expect(page.getByTestId('te-meter').first()).toBeVisible()
  await shot(page, 'time-entry-meters-f269')
})
