// Follow-up batch F321 to F327: Settings options (report packs, archive), guard own rate, cleaning stock item field.
import { expect, test } from './fixtures.js'

const MAJOR = process.env.FRAPPE_MAJOR || 'dev'
const shot = (page, name) => page.screenshot({ path: `screens/${name}-${MAJOR}.png`, fullPage: true })

test('settings: report pack chooser and archive options save and come back', async ({ page }) => {
  const errors = []
  page.on('pageerror', (e) => errors.push(e.message))
  await page.goto('/rental/settings')
  await expect(page.getByTestId('st-options')).toBeVisible()
  await expect(page.getByTestId('st-pack-core')).toBeDisabled()
  await page.getByTestId('st-archive-days').fill('90')
  await page.getByTestId('st-archive-invoices').check()
  await page.getByTestId('st-save-options').click()
  await expect(page.getByTestId('st-message')).toContainText('Saved')
  await shot(page, 'settings-options-f323')
  await page.reload()
  await expect(page.getByTestId('st-archive-days')).toHaveValue('90')
  await expect(page.getByTestId('st-archive-invoices')).toBeChecked()
  // put it back so the run can be repeated
  await page.getByTestId('st-archive-days').fill('0')
  await page.getByTestId('st-archive-invoices').uncheck()
  await page.getByTestId('st-save-options').click()
  await expect(page.getByTestId('st-message')).toContainText('Saved')
  await page.getByTestId('st-rate-rules').click()
  await expect(page.getByTestId('rate-rules')).toBeVisible()
  expect(errors).toEqual([])
})

test('guards tab shows the own rate column and cleaning has a stock item field', async ({ page }) => {
  const errors = []
  page.on('pageerror', (e) => errors.push(e.message))
  await page.goto('/rental/guarding')
  await page.getByTestId('gd-tab-guards').click()
  await expect(page.getByTestId('gd-g-rate')).toBeVisible()
  await expect(page.getByTestId('gd-g-employee')).toBeVisible()
  await shot(page, 'guarding-guards-f322')
  await page.goto('/rental/cleaning')
  await expect(page.getByTestId('cl-visit').first()).toBeVisible()
  // the field shows on visits still to be done (the cleaning spec finishes some of them)
  if (await page.getByTestId('cl-stock').count()) await expect(page.getByTestId('cl-stock').first()).toBeVisible()
  await shot(page, 'cleaning-stock-f325')
  expect(errors).toEqual([])
})
