// Batch AA screens and flows: API access (F148, F178) and Archive (F183).
import { expect, test } from './fixtures.js'

const MAJOR = process.env.FRAPPE_MAJOR || 'dev'
const shot = (page, name) => page.screenshot({ path: `screens/${name}-${MAJOR}.png`, fullPage: true })
const V1 = '/api/method/frappe_rental.api.v1.'

test('api access: make a key, call the API with it, rotate it, read usage', async ({ page, request }) => {
  const errors = []
  page.on('pageerror', (e) => errors.push(e.message))
  await page.goto('/rental/api-access')
  await expect(page.getByTestId('page-hint')).toBeVisible()
  await page.getByTestId('api-title').locator('input').or(page.locator('input[data-testid="api-title"]')).first().fill('E2E partner')
  await page.getByTestId('api-user').locator('input').or(page.locator('input[data-testid="api-user"]')).first().fill('Administrator')
  await page.getByTestId('api-scope-availability:read').check()
  await page.getByTestId('api-scope-bookings:read').check()
  await page.getByTestId('api-add').click()
  await expect(page.getByTestId('api-token-box')).toBeVisible()
  const token = (await page.getByTestId('api-token').innerText()).trim()
  expect(token).toMatch(/^RAK-\d+\./)
  await shot(page, 'api-access-f148')

  const headers = { 'X-Rental-Api-Key': token }
  const year = 2300 + Math.floor(Math.random() * 400)
  const free = await request.get(`${V1}availability`, {
    headers,
    params: { from_datetime: `${year}-05-01 10:00:00`, to_datetime: `${year}-05-02 10:00:00`, rental_type: 'E2E Kit Type', limit: 3 },
  })
  expect(free.ok(), await free.text()).toBeTruthy()
  expect(Array.isArray((await free.json()).message)).toBeTruthy()
  const noScope = await request.post(`${V1}create_booking`, { headers, data: {} })
  expect(noScope.status()).toBe(403)
  const noKey = await request.get(`${V1}bookings`)
  expect(noKey.status()).toBe(401)
  const spec = await request.get(`${V1}openapi_spec`)
  expect((await spec.json()).message.openapi).toBe('3.1.0')

  await page.getByTestId('api-saved').click()
  await expect(page.getByTestId('api-token-box')).toHaveCount(0)
  const row = page.getByTestId('api-key-row').filter({ hasText: 'E2E partner' }).first()
  await row.getByTestId('api-usage-btn').click()
  await expect(page.getByTestId('api-usage')).toContainText('E2E partner')
  await expect(page.getByTestId('api-usage')).toContainText('1')
  await shot(page, 'api-usage-f148')

  await row.getByTestId('api-rotate').click()
  await expect(page.getByTestId('api-token-box')).toBeVisible()
  const fresh = (await page.getByTestId('api-token').innerText()).trim()
  expect(fresh).not.toBe(token)
  const old = await request.get(`${V1}bookings`, { headers })
  expect(old.status()).toBe(401)
  const again = await request.get(`${V1}bookings`, { headers: { 'X-Rental-Api-Key': fresh } })
  expect(again.ok()).toBeTruthy()
  await expect(page.getByTestId('api-secrets').or(page.getByTestId('api-no-secrets'))).toBeVisible()
  expect(errors).toEqual([])
})

test('archive: check, archive now, view and restore', async ({ page }) => {
  const errors = []
  page.on('pageerror', (e) => errors.push(e.message))
  await page.goto('/rental/archive')
  await expect(page.getByTestId('page-hint')).toBeVisible()
  await page.getByTestId('archive-days').locator('input').or(page.locator('input[data-testid="archive-days"]')).first().fill('365')
  await page.getByTestId('archive-preview').click()
  await expect(page.getByTestId('archive-preview-text')).toContainText('ready to move')
  if (await page.getByTestId('archive-now').isEnabled()) {
    await shot(page, 'archive-f183')
    await page.getByTestId('archive-now').click()
    await expect(page.getByTestId('archive-message')).toContainText('archived')
  }
  await expect(page.getByTestId('archive-row').first()).toBeVisible()
  await page.getByTestId('archive-view').first().click()
  await expect(page.getByTestId('archive-detail')).toBeVisible()
  await shot(page, 'archive-detail-f183')
  const before = await page.getByTestId('archive-row').count()
  await page.getByTestId('archive-restore').first().click()
  await expect(page.getByTestId('archive-message')).toContainText('restored')
  await expect(page.getByTestId('archive-row')).toHaveCount(before - 1)
  expect(errors).toEqual([])
})
