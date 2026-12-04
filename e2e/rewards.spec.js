// Credit, gift cards, loyalty, referrals, quotes, payment plans and reviews (F043, F028, F027, F083, F019, F059, F072):
// the staff and portal screens on top of the services.
import { expect, test } from './fixtures.js'

const MAJOR = process.env.FRAPPE_MAJOR || 'dev'
const day = (n) => new Date(Date.now() + n * 86400000).toISOString().slice(0, 10)
const LOGIN = { usr: 'e2e-returning@example.com', pwd: 'E2e-Returning-1' }
const shot = (page, name) => page.screenshot({ path: `screens/${name}-${MAJOR}.png`, fullPage: true })
let offset = 900 + Math.floor(Math.random() * 300)

test('gift cards: issue a card, then cancel it', async ({ page }) => {
  await page.goto('/rental/gift-cards')
  await page.getByTestId('gc-new').click()
  await page.locator('[data-testid="gc-amount"]').fill('75')
  await page.getByTestId('gc-issue').click()
  await expect(page.getByTestId('gc-issued')).toContainText('Code:')
  const code = (await page.getByTestId('gc-issued').locator('b').textContent()).trim()
  await shot(page, 'gift-cards-f028')
  const row = page.getByTestId('gc-row').filter({ hasText: code })
  await expect(row).toContainText('Active')
  await row.getByTestId('gc-cancel').click()
  await expect(row).toContainText('Cancelled', { timeout: 15000 }) // held back 6 seconds for the undo toast (F103)
})

test('quotes: a draft is sent, then accepted', async ({ page, api }) => {
  const bike = (await (await page.request.get('/api/method/frappe_rental.api.public.items', { params: { rental_type: 'E2E Shop Type' } })).json()).message.items.find((i) => i.item_name === 'E2E Bike').name
  offset += 5
  const { quote } = await api('quote.create_quote', {
    customer: 'E2E Customer',
    rental_item: bike,
    from_datetime: `${day(offset)} 10:00:00`,
    to_datetime: `${day(offset + 2)} 10:00:00`,
    note: 'e2e quote',
  })
  await page.goto('/rental/quotes')
  const row = page.getByTestId('q-row').filter({ hasText: quote })
  await expect(row).toContainText('Draft')
  await shot(page, 'quotes-draft-f019')
  await row.getByTestId('q-send').click()
  await expect(row).toContainText('Sent')
  await shot(page, 'quotes-sent-f019')
  await row.getByTestId('q-accept').click()
  await expect(row).toContainText('Converted')
})

test('customer 360: add credit and adjust points', async ({ page }) => {
  await page.goto('/rental/customer/E2E Customer')
  const credit = page.getByTestId('rw-credit')
  await expect(credit).toBeVisible()
  await page.locator('[data-testid="rw-amount"]').fill('25')
  await page.getByTestId('rw-add-credit').click()
  await expect(page.getByTestId('rw-entry').first()).toContainText('Manual')
  await page.locator('[data-testid="rw-adjust"]').fill('40')
  await page.getByTestId('rw-adjust-go').click()
  await expect(page.getByTestId('rw-points')).not.toHaveText('0')
  await shot(page, 'customer-rewards-f043')
})

test('payment plan tab on a booking', async ({ page, api, browser }) => {
  const bike = (await (await page.request.get('/api/method/frappe_rental.api.public.items', { params: { rental_type: 'E2E Shop Type' } })).json()).message.items.find((i) => i.item_name === 'E2E Bike').name
  offset += 5
  const ctx = await browser.newContext()
  const guest = await ctx.newPage()
  expect((await guest.request.post('/api/method/login', { data: LOGIN })).ok()).toBeTruthy()
  const res = await guest.request.post('/api/method/frappe_rental.api.checkout.start', {
    data: { booking: JSON.stringify({ item: bike, from_datetime: `${day(offset)} 10:00:00`, to_datetime: `${day(offset + 3)} 10:00:00`, details: {} }) },
    headers: { 'X-Frappe-CSRF-Token': 'test' },
  })
  const booking = (await res.json()).message.name
  await ctx.close()
  await page.goto(`/rental/bookings/${booking}`)
  await page.getByRole('button', { name: 'Payment plan' }).click()
  await page.locator('[data-testid="plan-first"]').fill(day(offset - 10))
  await page.getByTestId('plan-create').click()
  await expect(page.getByTestId('plan-row')).toHaveCount(3)
  await shot(page, 'payment-plan-f059')
  await page.getByTestId('plan-row').first().getByTestId('plan-paid').click()
  await expect(page.getByTestId('plan-row').first()).toContainText('Paid')
})

test('reviews: nothing waiting shows the empty state', async ({ page }) => {
  await page.goto('/rental/reviews')
  await expect(page.getByTestId('reviews')).toBeVisible()
  await shot(page, 'reviews-f072')
})

test('portal: my account redeems a gift card', async ({ page, api, browser }) => {
  const { code } = await api('gift_card.issue_card', { amount: 50 })
  const ctx = await browser.newContext()
  const me = await ctx.newPage()
  await me.route('**/socket.io/**', (route) => route.abort())
  expect((await me.request.post('/api/method/login', { data: LOGIN })).ok()).toBeTruthy()
  await me.goto('/rental/my-account')
  await expect(me.getByTestId('ma-credit')).toBeVisible()
  await me.locator('[data-testid="ma-code"]').fill(code)
  await me.getByTestId('ma-redeem').click()
  await expect(me.getByTestId('ma-message')).toContainText('Gift card added')
  await expect(me.getByTestId('ma-entry').first()).toBeVisible()
  await me.screenshot({ path: `screens/my-account-f027-${MAJOR}.png`, fullPage: true })
  await ctx.close()
})
