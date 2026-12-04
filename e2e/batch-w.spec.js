// Batch W screens: cash drawer (F061), files panel with voice notes and photo markup (F160, F162), technician jobs
// (F158), mobile today (F165), overbooked list (F007), inline edit (F097), split and merge (F015).
import { expect, test } from './fixtures.js'

const MAJOR = process.env.FRAPPE_MAJOR || 'dev'
const shot = (page, name) => page.screenshot({ path: `screens/${name}-${MAJOR}.png`, fullPage: true })
const field = (page, id) => page.locator(`[data-testid="${id}"] input, input[data-testid="${id}"]`)

test('cash drawer: open, move cash, close with a variance', async ({ page, api }) => {
  // leave no drawer open from an earlier run (an error response would leak a transaction on `bench serve`)
  const state = await api('cash_drawer.drawer')
  if (state.session) await api('cash_drawer.close_drawer', { counted: state.session.expected_cash })
  const errors = []
  page.on('pageerror', (e) => errors.push(e.message))
  await page.goto('/rental/cash-drawer')
  await field(page, 'cd-float').fill('100')
  await page.getByTestId('cd-open-btn').click()
  await expect(page.getByTestId('cd-expected')).toHaveText('100')
  await page.getByTestId('cd-kind').click()
  await page.getByRole('option', { name: 'Pay in', exact: true }).click()
  await field(page, 'cd-amount').fill('25')
  await field(page, 'cd-note').fill('Change from the bank')
  await page.getByTestId('cd-record').click()
  await expect(page.getByTestId('cd-expected')).toHaveText('125')
  await shot(page, 'cash-drawer-f061')
  await field(page, 'cd-counted').fill('124')
  await page.getByTestId('cd-close-btn').click()
  await expect(page.getByTestId('cd-closed')).toContainText('-1')
  await shot(page, 'cash-drawer-closed-f061')
  expect(errors).toEqual([])
})

async function draftWithTwoLines(api) {
  const kit = await api('setup.get_records', { doctype: 'Rental Unit', search: 'E2E KIT-0', page_length: 20 })
  const [a, b] = kit.rows
  const customers = await api('setup.get_records', { doctype: 'Customer', search: 'E2E Customer', page_length: 5 })
  const item = (await api('setup.get_record', { doctype: 'Rental Unit', name: a.name })).rental_item
  const stamp = 10 + Math.floor(Math.random() * 15)
  return (
    await api('booking.create', {
      booking: {
        customer: customers.rows[0].name,
        rental_type: 'E2E Kit Type',
        from_datetime: `2032-02-${stamp} 10:00`,
        to_datetime: `2032-02-${stamp + 2} 10:00`,
        lines: [{ rental_item: item, rental_unit: a.name }, { rental_item: item, rental_unit: b.name }],
      },
      hold: 0,
    })
  ).name
}

test('booking: split a line off, then merge it back; files panel', async ({ page, api }) => {
  const name = await draftWithTwoLines(api)
  await page.goto(`/rental/bookings/${name}`)
  await page.getByTestId('action-split').click()
  await page.getByTestId('split-row').last().check()
  await shot(page, 'booking-split-merge-f015')
  await page.getByTestId('split-go').click()
  await expect(page).not.toHaveURL(new RegExp(`${name}$`))
  const fresh = page.url().split('/').pop()
  await page.goto(`/rental/bookings/${name}`)
  await page.getByTestId('action-split').click()
  await field(page, 'merge-source').fill(fresh)
  await page.getByTestId('merge-go').click()
  await expect(page.getByTestId('lines').locator('tbody tr')).toHaveCount(2)

  await page.getByRole('button', { name: 'Files' }).click()
  await expect(page.getByTestId('files-panel')).toBeVisible()
  await page.getByTestId('fp-upload').setInputFiles({ name: 'note.txt', mimeType: 'text/plain', buffer: Buffer.from('walk-round notes') })
  await expect(page.getByTestId('fp-file')).toHaveCount(1)
  await shot(page, 'booking-files-f162')
})

test('photo markup draws on a picture and saves it', async ({ page, api }) => {
  const name = await draftWithTwoLines(api)
  await page.goto(`/rental/bookings/${name}`)
  await page.getByRole('button', { name: 'Files' }).click()
  const png = Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==', 'base64')
  await page.getByTestId('fp-annotate-pick').setInputFiles({ name: 'dent.png', mimeType: 'image/png', buffer: png })
  await expect(page.getByTestId('fp-canvas')).toBeVisible()
  const box = await page.getByTestId('fp-canvas').boundingBox()
  await page.mouse.move(box.x + 2, box.y + 2)
  await page.mouse.down()
  await page.mouse.move(box.x + box.width - 2, box.y + box.height - 2)
  await page.mouse.up()
  await shot(page, 'photo-markup-f160')
  await page.getByTestId('fp-save-annotation').click()
  await expect(page.getByTestId('fp-file').filter({ hasText: 'annotated' })).toHaveCount(1)
})

test('technician page lists tasks and visits', async ({ page }) => {
  await page.goto('/rental/my-jobs')
  await expect(page.getByTestId('tj-task').first()).toBeVisible()
  await expect(page.getByTestId('tj-visit').first()).toBeVisible()
  await shot(page, 'my-jobs-f158')
})

test('mobile today view shows swipe rows', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 800 })
  await page.goto('/rental/mobile-today')
  await expect(page.getByTestId('mobile-today')).toBeVisible()
  await shot(page, 'mobile-today-f165')
})

test('overbooked page loads', async ({ page }) => {
  await page.goto('/rental/overbooked')
  await expect(page.getByTestId('ob-empty')).toBeVisible()
  await shot(page, 'overbooked-f007')
})

test('inline edit saves one cell', async ({ page }) => {
  await page.goto('/rental/units')
  const cell = page.getByTestId('inline-cell').first()
  await expect(cell).toBeVisible()
  await cell.dblclick()
  const box = page.getByTestId('inline-input')
  await box.fill(`BC-${Date.now() % 100000}`)
  await box.press('Enter')
  await expect(page.getByTestId('inline-error')).toHaveCount(0)
  await shot(page, 'inline-edit-f097')
})
