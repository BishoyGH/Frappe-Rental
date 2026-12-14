import { expect, test } from '@playwright/test'
import fs from 'node:fs'

const ADMIN_PASSWORD = process.env.ADMIN_PASSWORD || 'admin'
const SHOTS = process.env.SCREENS_DIR || 'screens'
const MAJOR = process.env.FRAPPE_MAJOR || 'x'
const RUN = Date.now().toString(36)
const seed = {}

async function post(request, doctype, body) {
  const res = await request.post(`/api/resource/${encodeURIComponent(doctype)}`, { data: body })
  expect(res.ok(), `${doctype}: ${await res.text()}`).toBeTruthy()
  return (await res.json()).data
}
const stamp = (days) => new Date(Date.now() + days * 864e5).toISOString().slice(0, 10)

test.describe.configure({ mode: 'serial' })

test('guest is sent to login', async ({ page }) => {
  await page.goto('/rental')
  await expect(page).toHaveURL(/\/login\?redirect-to=/)
})

// frappe-ui selects are comboboxes: open, then pick the option by its label
async function choose(page, testid, label) {
  await page.getByTestId(testid).click()
  await page.getByRole('option', { name: label, exact: true }).click()
}

test.describe('staff screens', () => {
  test.beforeEach(async ({ page }) => {
    const res = await page.request.post('/api/method/login', { data: { usr: 'Administrator', pwd: ADMIN_PASSWORD } })
    expect(res.ok()).toBeTruthy()
  })

  test('seed data through the Desk API', async ({ request, page }) => {
    await page.request.post('/api/method/login', { data: { usr: 'Administrator', pwd: ADMIN_PASSWORD } })
    const rq = page.request
    seed.customer = (await post(rq, 'Customer', { customer_name: `Smoke ${RUN}`, customer_type: 'Individual' })).name
    seed.type = (await post(rq, 'Rental Type', { type_name: `Smoke type ${RUN}`, mode: 'Resource', time_unit: 'Day', requires_hold: 0 })).name
    const card = await post(rq, 'Rental Rate Card', { card_name: `Smoke card ${RUN}`, currency: 'USD', rates: [{ time_unit: 'Day', rate: 100 }] })
    seed.item = await post(rq, 'Rental Item', { item_name: `Smoke item ${RUN}`, rental_type: seed.type, rate_card: card.name })
    seed.unit = await post(rq, 'Rental Unit', { unit_name: `Smoke unit ${RUN}`, rental_item: seed.item.name })
  })

  async function shot(page, name) {
    fs.mkdirSync(SHOTS, { recursive: true })
    await page.screenshot({ path: `${SHOTS}/${name}-r6-${MAJOR}.png`, fullPage: true })
  }
  async function open(page, path, title) {
    await page.goto(`/rental${path}`)
    await expect(page.getByTestId('page-title')).toHaveText(title)
  }

  test('shell and sidebar list the screens', async ({ page }) => {
    await page.goto('/rental')
    await expect(page.getByTestId('sidebar')).toBeVisible()
    await expect(page.getByTestId('page-title')).toHaveText('Today')
    await expect(page.getByTestId('sidebar').getByRole('link')).toHaveCount(11) // the 11 screens; Desk is in the user menu
    await shot(page, 'today')
  })

  test('three-step booking creates a confirmed order', async ({ page }) => {
    await open(page, '/book', 'New booking')
    await page.getByTestId('bk-customer').fill(seed.customer)
    await page.getByRole('listbox').getByRole('option', { name: seed.customer }).first().click()
    await choose(page, 'bk-type', seed.type)
    await choose(page, 'bk-item', `Smoke item ${RUN}`)
    await shot(page, 'book-1')
    await page.getByTestId('bk-next').click()
    await page.getByTestId('bk-start').fill(`${stamp(3)}T09:00`)
    await page.getByTestId('bk-end').fill(`${stamp(5)}T09:00`)
    await shot(page, 'book-2')
    await page.getByTestId('bk-check').click()
    await expect(page.getByTestId('bk-summary')).toContainText(seed.item.name)
    await shot(page, 'book-3')
    await page.getByTestId('bk-confirm').click()
    await expect(page.getByTestId('page-title')).toHaveText(/^RO-/)
    await expect(page.getByTestId('status')).toHaveText('Confirmed')
    seed.order = (await page.getByTestId('page-title').textContent()).trim()
    await shot(page, 'order')
  })

  test('orders list, handover out and back', async ({ page }) => {
    await open(page, '/orders', 'Orders')
    await page.getByTestId('orders-search').fill(seed.order)
    await expect(page.getByTestId('order-table')).toContainText(seed.order)
    await shot(page, 'orders')
    await page.goto(`/rental/handover?order=${seed.order}`)
    await expect(page.getByText(seed.unit.name).first()).toBeVisible()
    await page.getByTestId('ho-signed').fill('Smoke')
    await shot(page, 'handover')
    await page.getByTestId('ho-complete').click()
    await expect(page.getByTestId('ho-done')).toBeVisible()
  })

  for (const [path, title, shotName] of [
    ['/', 'Today', 'today'],
    ['/calendar', 'Calendar', 'calendar'],
    ['/availability', 'Availability', 'availability'],
    ['/inbox', 'Inbox', 'inbox'],
    ['/visits', 'Visits', 'visits'],
    ['/catalogue', 'Catalogue', 'catalogue'],
    ['/reports', 'Reports', 'reports'],
    ['/settings', 'Settings', 'settings'],
  ]) {
    test(`screen ${title} loads without errors`, async ({ page }) => {
      const errors = []
      page.on('pageerror', (e) => errors.push(e.message))
      await open(page, path, title)
      await expect(page.getByTestId('error')).toHaveCount(0)
      if (title === 'Availability') {
        await page.getByTestId('av-search').click()
        await expect(page.getByTestId('av-results')).toBeVisible()
      }
      if (title === 'Catalogue') await expect(page.getByTestId('cat-units')).toContainText(`Smoke unit ${RUN}`)
      if (title === 'Reports') await expect(page.getByTestId('report-cards')).toBeVisible()
      await page.waitForTimeout(300)
      await shot(page, shotName)
      expect(errors).toEqual([])
    })
  }
})
