// Batch X screens: time entry (F252), timer (F253), approvals (F255), unbilled hours (F256), parts (F258),
// hours on the customer's booking and contract pages (F257).
import { expect, test } from './fixtures.js'

const MAJOR = process.env.FRAPPE_MAJOR || 'dev'
const shot = (page, name) => page.screenshot({ path: `screens/${name}-${MAJOR}.png`, fullPage: true })
const field = (page, id) => page.locator(`[data-testid="${id}"] input, input[data-testid="${id}"]`)

async function pickBooking(page) {
  await page.getByTestId('te-booking').click()
  await page.getByRole('option', { name: /RB-/ }).first().click()
}

test('time entry: log hours, see the totals and the allowance', async ({ page }) => {
  const errors = []
  page.on('pageerror', (e) => errors.push(e.message))
  await page.goto('/rental/time-entry')
  await expect(page.getByTestId('te-log')).toBeVisible()
  await expect(page.getByTestId('te-totals')).toBeVisible()
  await pickBooking(page)
  await expect(page.getByTestId('te-pool')).toContainText('left')
  await field(page, 'te-hours').fill('0.5')
  await field(page, 'te-note').fill('Cleanup')
  await page.getByTestId('te-parts').locator('summary').click()
  await shot(page, 'time-entry-f252')
  await page.getByTestId('te-submit').click()
  await expect(page.getByTestId('te-message')).toContainText('Logged')
  await expect(page.getByTestId('te-error')).toHaveCount(0)
  expect(errors).toEqual([])
})

test('timer: start, stop and log', async ({ page, api }) => {
  await api('timesheets.timer_discard')
  await page.goto('/rental/time-entry')
  await pickBooking(page)
  await page.getByTestId('te-start').click()
  await expect(page.getByTestId('te-clock')).toBeVisible()
  await shot(page, 'timer-f253')
  await page.getByTestId('te-stop').click()
  await expect(page.getByTestId('te-message')).toContainText('Logged')
  await expect(page.getByTestId('te-start')).toBeVisible()
})

test('approvals tab: approve an entry', async ({ page }) => {
  await page.goto('/rental/time-entry?tab=approvals')
  const row = page.getByTestId('te-pending').first()
  await expect(row).toContainText('1.5')
  await shot(page, 'timesheet-approvals-f255')
  await row.getByTestId('te-approve').click()
  await expect(page.getByTestId('te-error')).toHaveCount(0)
  await expect(page.getByTestId('te-approvals-empty')).toBeVisible()
})

test('unbilled hours: alert on the Today board, then bill them', async ({ page }) => {
  await page.goto('/rental/today-board')
  await expect(page.getByTestId('tb-unbilled')).toBeVisible()
  await shot(page, 'today-unbilled-f256')
  await page.getByTestId('tb-unbilled').click()
  const row = page.getByTestId('te-unbilled-row').first()
  await expect(row).toBeVisible()
  await shot(page, 'unbilled-hours-f256')
  await row.getByTestId('te-bill-now').click()
  await expect(page.getByTestId('te-unbilled-empty')).toBeVisible()
})

test('customer sees the hours worked on a booking and a contract', async ({ browser }) => {
  const context = await browser.newContext()
  const page = await context.newPage()
  await page.route('**/socket.io/**', (route) => route.abort())
  const res = await page.request.post('/api/method/login', { data: { usr: 'e2e-returning@example.com', pwd: 'E2e-Returning-1' } })
  expect(res.ok()).toBeTruthy()
  await page.goto('/rental/my-bookings')
  await page.getByText('Confirmed').first().click()
  await expect(page.getByTestId('mb-hours-row').first()).toBeVisible()
  await shot(page, 'my-booking-hours-f257')
  await page.goto('/rental/my-contracts')
  await page.locator('a[href*="/rental/my-contracts/"]').last().click() // the oldest: ours
  await expect(page.getByTestId('mc-pool')).toBeVisible()
  await shot(page, 'my-contract-hours-f257')
  await context.close()
})
