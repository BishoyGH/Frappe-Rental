// Security guarding (F275 to F283): today board with a shortfall, guards with a licence problem, posts, incidents, portal.
import { expect, test } from './fixtures.js'

const MAJOR = process.env.FRAPPE_MAJOR || 'dev'
const shot = (page, name) => page.screenshot({ path: `screens/${name}-${MAJOR}.png`, fullPage: true })

test('guarding: today board, guards, posts, incidents', async ({ page }) => {
  const errors = []
  page.on('pageerror', (e) => errors.push(e.message))
  await page.goto('/rental/guarding')
  await expect(page.getByTestId('page-hint')).toBeVisible()
  const post = page.getByTestId('gd-post').filter({ hasText: 'E2E Tower' })
  await expect(post).toBeVisible()
  await expect(post.getByTestId('gd-cover').first()).toContainText('2 / 2')
  await expect(post.getByTestId('gd-cover').nth(1)).toContainText('Short by')
  await shot(page, 'guarding-today-f278')

  await page.getByTestId('gd-tab-guards').click()
  await expect(page.getByTestId('gd-problem').first()).toContainText('Medical fitness expired')
  await page.getByTestId('gd-equip-open').first().click()
  await expect(page.getByTestId('gd-equip')).toContainText('Radio')
  await shot(page, 'guarding-guards-f276')

  await page.getByTestId('gd-tab-posts').click()
  await expect(page.getByTestId('gd-post-row').filter({ hasText: 'E2E Tower' })).toBeVisible()
  await shot(page, 'guarding-posts-f277')

  await page.getByTestId('gd-tab-roster').click()
  await shot(page, 'guarding-roster-f278')

  await page.getByTestId('gd-tab-incidents').click()
  await expect(page.getByTestId('gd-incident').first()).toContainText('barrier')
  await page.getByTestId('gd-i-post').click()
  await page.getByRole('option', { name: 'E2E Tower' }).click()
  await page.getByTestId('gd-i-text').fill('Visitor without a pass turned away')
  await page.getByTestId('gd-i-save').click()
  await expect(page.getByTestId('gd-message')).toContainText('Incident reported')
  await shot(page, 'guarding-incidents-f282')
  expect(errors).toEqual([])
})

test('customer sees the incidents shared with them', async ({ browser }) => {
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
    if (await page.getByTestId('mc-incidents').isVisible().catch(() => false)) {
      found = true
      break
    }
  }
  expect(found).toBeTruthy()
  await expect(page.getByTestId('mc-incident').first()).toContainText('barrier')
  await shot(page, 'my-contract-incidents-f282')
})
