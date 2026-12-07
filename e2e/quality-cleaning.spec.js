// Guard billing (F280, F281) and cleaning (F285 to F290): billing tab, cleaning day board, sites, crews, quality, billing, portal.
import { expect, test } from './fixtures.js'

const MAJOR = process.env.FRAPPE_MAJOR || 'dev'
const shot = (page, name) => page.screenshot({ path: `screens/${name}-${MAJOR}.png`, fullPage: true })

test('guard billing tab previews a period', async ({ page }) => {
  const errors = []
  page.on('pageerror', (e) => errors.push(e.message))
  await page.goto('/rental/guarding')
  await page.getByTestId('gd-tab-posts').click()
  await expect(page.getByTestId('gd-post-row').filter({ hasText: 'E2E Tower' })).toContainText('500')
  await page.getByTestId('gd-tab-billing').click()
  await page.getByTestId('gd-b-post').click()
  await page.getByRole('option', { name: 'E2E Tower' }).click()
  await page.getByTestId('gd-b-preview').click()
  await expect(page.getByTestId('gd-b-result')).toContainText('shifts worked')
  await expect(page.getByTestId('gd-b-net')).not.toHaveText('0')
  await shot(page, 'guarding-billing-f280')
  expect(errors).toEqual([])
})

test('cleaning: day board, sites, crews, quality, billing', async ({ page }) => {
  const errors = []
  page.on('pageerror', (e) => errors.push(e.message))
  await page.goto('/rental/cleaning')
  await expect(page.getByTestId('page-hint')).toBeVisible()
  await expect(page.getByTestId('cl-visit').filter({ hasText: 'E2E Office Block' }).first()).toBeVisible()
  await expect(page.getByTestId('cl-missed')).toContainText('E2E Office Block')
  await expect(page.getByTestId('cl-low')).toContainText('2/5')
  await page.getByTestId('cl-hours').first().fill('2')
  await page.getByTestId('cl-item').first().fill('Floor cleaner')
  await page.getByTestId('cl-finish').first().click()
  await expect(page.getByTestId('cl-message')).toContainText('Visit finished')
  await shot(page, 'cleaning-today-f287')

  await page.getByTestId('cl-tab-sites').click()
  await expect(page.getByTestId('cl-site-row').filter({ hasText: 'E2E Office Block' })).toContainText('320')
  await shot(page, 'cleaning-sites-f286')

  await page.getByTestId('cl-tab-crews').click()
  await expect(page.getByTestId('cl-crew-row').filter({ hasText: 'E2E Crew One' })).toContainText('Ali')
  await shot(page, 'cleaning-crews-f286')

  await page.getByTestId('cl-tab-quality').click()
  await expect(page.getByTestId('cl-quality-row').first()).toContainText('E2E Office Block')
  await shot(page, 'cleaning-quality-f289')

  await page.getByTestId('cl-tab-billing').click()
  await page.getByTestId('cl-b-site').click()
  await page.getByRole('option', { name: 'E2E Office Block' }).click()
  await page.getByTestId('cl-b-start').fill(new Date().toISOString().slice(0, 8) + '01')
  await page.getByTestId('cl-b-end').fill(new Date().toISOString().slice(0, 10))
  await page.getByTestId('cl-b-preview').click()
  await expect(page.getByTestId('cl-b-net')).toHaveText('1280')
  await shot(page, 'cleaning-billing-f290')
  expect(errors).toEqual([])
})

test('customer sees cleaning visits on the contract', async ({ browser }) => {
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
    if (await page.getByTestId('mc-cleaning').isVisible().catch(() => false)) {
      found = true
      break
    }
  }
  expect(found).toBeTruthy()
  await expect(page.getByTestId('mc-clean-visit').first()).toBeVisible()
  await shot(page, 'my-contract-cleaning-f289')
})
