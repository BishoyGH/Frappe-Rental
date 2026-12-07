// Business reports (F284, F291 to F296): packs follow what is installed, cards, a report with a period, saved period, CSV.
import { expect, test } from './fixtures.js'

const MAJOR = process.env.FRAPPE_MAJOR || 'dev'
const shot = (page, name) => page.screenshot({ path: `screens/${name}-${MAJOR}.png`, fullPage: true })

test('business reports: packs, cards, a report, saved period, export', async ({ page }) => {
  const errors = []
  page.on('pageerror', (e) => errors.push(e.message))
  await page.goto('/rental/business-reports')
  await expect(page.getByTestId('page-hint')).toBeVisible()
  await expect(page.getByTestId('nr-pack-core')).toBeVisible()
  await expect(page.getByTestId('nr-card').first()).toBeVisible()
  await shot(page, 'reports-core-f291')

  // security guarding pack (the fixture has the post "E2E Tower")
  await page.getByTestId('nr-pack-guarding').click()
  await expect(page.getByTestId('nr-card').filter({ hasText: 'Places filled today' })).toBeVisible()
  await page.getByTestId('nr-report-guarding.coverage').click()
  await expect(page.getByTestId('nr-row').filter({ hasText: 'E2E Tower' })).toBeVisible()
  await shot(page, 'reports-guarding-f284')

  // saved period, then the report opens on it
  await page.getByTestId('nr-save-days').click()
  await expect(page.getByTestId('nr-message')).toContainText('saved')
  await page.reload()
  await page.getByTestId('nr-pack-guarding').click()
  await page.getByTestId('nr-report-guarding.incidents').click()
  await expect(page.getByTestId('nr-table')).toBeVisible()
  await page.getByTestId('nr-report-guarding.coverage').click()
  await expect(page.getByTestId('nr-clear')).toBeVisible()
  await page.getByTestId('nr-clear').click()
  await expect(page.getByTestId('nr-message')).toContainText('removed')

  // cleaning and machines packs
  await page.getByTestId('nr-pack-cleaning').click()
  await page.getByTestId('nr-report-cleaning.quality').click()
  await shot(page, 'reports-cleaning-f292')
  await page.getByTestId('nr-pack-machines').click()
  await page.getByTestId('nr-report-machines.allowance').click()
  await expect(page.getByTestId('nr-row').first()).toBeVisible()
  await shot(page, 'reports-machines-f292')

  const download = page.waitForEvent('download')
  await page.getByTestId('nr-export').click()
  expect((await download).suggestedFilename()).toContain('machines.allowance')
  expect(errors).toEqual([])
})
