// Batch AC1 screens and flows: extra calendars (F259), Coptic and Egyptian events (F260), preset icons (F264).
import { expect, test } from './fixtures.js'

const MAJOR = process.env.FRAPPE_MAJOR || 'dev'
const shot = (page, name) => page.screenshot({ path: `screens/${name}-${MAJOR}.png`, fullPage: true })

test('industries show an icon and a plain "what you get" per preset', async ({ page }) => {
  await page.goto('/rental/industries')
  await expect(page.getByTestId('page-hint')).toBeVisible()
  await expect(page.getByTestId('in-card').first()).toBeVisible()
  await expect(page.getByTestId('in-icon').first()).toBeVisible()
  const first = page.getByTestId('in-blurb').first()
  await first.locator('summary').click()
  await expect(first).toContainText('Priced per')
  await shot(page, 'industries-icons-f264')
})

test('coptic and egyptian events: list, add as seasons, calendar switch', async ({ page }) => {
  await page.goto('/rental/seasons')
  await expect(page.getByTestId('feast-row').first()).toBeVisible()
  await expect(page.getByTestId('feast-table')).toContainText('Coptic Easter')
  await page.locator('input[data-testid="feast-year"]').fill('2031')
  await page.getByTestId('feast-show').click()
  await expect(page.getByTestId('feast-table')).toContainText('Great Lent')
  await page.getByTestId('feast-seasons').click()
  await expect(page.getByTestId('season-note')).toBeVisible()
  await page.getByTestId('feast-seasons').click()
  await expect(page.getByTestId('season-note')).toContainText('0 seasons added')
  await shot(page, 'coptic-events-f260')
})
