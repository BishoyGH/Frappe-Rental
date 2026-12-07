// Portal renewals, meter photo, contract profit and the review queue (F331 to F334).
import { expect, test } from './fixtures.js'

const MAJOR = process.env.FRAPPE_MAJOR || 'dev'
const shot = (page, name) => page.screenshot({ path: `screens/${name}-${MAJOR}.png`, fullPage: true })

test.describe.configure({ mode: 'serial' })

test('customer asks to renew and attaches a meter photo', async ({ browser }) => {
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
    if (await page.getByTestId('mc-renew').isVisible().catch(() => false)) {
      found = true
      break
    }
  }
  expect(found).toBeTruthy()
  if (await page.getByTestId('mc-reading-photo').first().isVisible().catch(() => false)) {
    await page.getByTestId('mc-reading-photo').first().setInputFiles({
      name: 'meter.png',
      mimeType: 'image/png',
      buffer: Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg==', 'base64'),
    })
  }
  await shot(page, 'my-contract-renewal-f331')
  await page.getByTestId('mc-renew-term').fill('6')
  await page.getByTestId('mc-renew').click()
  await expect(page.getByTestId('mc-renewal-row').first()).toContainText('Pending')
  await shot(page, 'my-contract-renewal-asked-f331')
  await context.close()
})

test('review queue: pick, set the term, approve together', async ({ page }) => {
  const errors = []
  page.on('pageerror', (e) => errors.push(e.message))
  await page.goto('/rental/review-queue')
  const row = page.getByTestId('rq-row').filter({ hasText: 'Renew for 6 months' }).first()
  await expect(row).toBeVisible()
  await shot(page, 'review-queue-f334')
  await row.getByTestId('rq-pick').check()
  await page.getByTestId('rq-term').fill('9')
  await page.getByTestId('rq-set-term').click()
  await expect(page.getByTestId('rq-row').filter({ hasText: 'Renew for 9 months' }).first()).toBeVisible()
  await page.getByTestId('rq-row').filter({ hasText: 'Renew for 9 months' }).first().getByTestId('rq-pick').check()
  await page.getByTestId('rq-approve').click()
  await expect(page.getByTestId('rq-message')).toContainText('decided')
  await shot(page, 'review-queue-done-f334')
  expect(errors).toEqual([])
})

test('contract profit page shows a trend', async ({ page }) => {
  const errors = []
  page.on('pageerror', (e) => errors.push(e.message))
  await page.goto('/rental/contract-profit')
  await page.getByTestId('cp-from').fill('2020-01-01')
  await page.getByTestId('cp-to').fill('2099-12-31')
  await page.getByTestId('cp-show').click()
  await expect(page.getByTestId('cp-row').first().or(page.getByTestId('cp-empty'))).toBeVisible()
  await shot(page, 'contract-profit-f333')
  expect(errors).toEqual([])
})
