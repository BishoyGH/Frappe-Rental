// Printer and copier support (F297 to F305): the Machines page and the contract Renewal tab.
import { expect, test } from './fixtures.js'

const MAJOR = process.env.FRAPPE_MAJOR || 'dev'
const shot = (page, name) => page.screenshot({ path: `screens/${name}-${MAJOR}.png`, fullPage: true })

test('machines page: brands, spare parts, invoice line text', async ({ page }) => {
  const errors = []
  page.on('pageerror', (e) => errors.push(e.message))
  await page.goto('/rental/machines')
  await expect(page.getByTestId('page-hint')).toBeVisible()
  await expect(page.getByTestId('mc-brand-row').first()).toBeVisible()
  await shot(page, 'machines-brands-f303')

  await page.getByTestId('mc-tab-parts').click()
  await expect(page.getByTestId('mc-part-row').first()).toBeVisible()
  await shot(page, 'machines-parts-f304')

  await page.getByTestId('mc-tab-text').click()
  await expect(page.getByTestId('mc-text')).toBeVisible()
  await shot(page, 'machines-line-text-f301')
  expect(errors).toEqual([])
})

test('contract renewal tab previews the next term without renewing', async ({ page }) => {
  const errors = []
  page.on('pageerror', (e) => errors.push(e.message))
  const res = await page.request.get('/api/resource/Rental Contract', {
    params: { filters: JSON.stringify([['allowance_period', '=', 'Monthly'], ['status', '=', 'Active']]), fields: JSON.stringify(['name']), limit_page_length: 1 },
  })
  expect(res.ok()).toBeTruthy()
  const name = (await res.json()).data[0].name
  await page.goto(`/rental/contracts/${name}`)
  await page.getByTestId('tab-Renewal').click()
  await expect(page.getByTestId('ct-renewal')).toBeVisible()
  await page.getByTestId('ren-term').fill('12')
  await page.getByTestId('ren-preview').click()
  await expect(page.getByTestId('ren-table')).toBeVisible()
  await expect(page.getByTestId('ren-row').first()).toBeVisible()
  await shot(page, 'contract-renewal-f302')
  expect(errors).toEqual([])
})
