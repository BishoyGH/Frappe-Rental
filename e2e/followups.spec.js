// Follow-ups to the rewards batch: the customer's quote link (F019), payment plan and add-on shop on the portal
// booking (F059, F082), and the undo toast (F103).
import { expect, test } from './fixtures.js'

const MAJOR = process.env.FRAPPE_MAJOR || 'dev'
const day = (n) => new Date(Date.now() + n * 86400000).toISOString().slice(0, 10)
const LOGIN = { usr: 'e2e-returning@example.com', pwd: 'E2e-Returning-1' }
const shot = (page, name) => page.screenshot({ path: `screens/${name}-${MAJOR}.png`, fullPage: true })
let offset = 1300 + Math.floor(Math.random() * 300)

const bikeOf = async (page) =>
  (await (await page.request.get('/api/method/frappe_rental.api.public.items', { params: { rental_type: 'E2E Shop Type' } })).json()).message.items.find((i) => i.item_name === 'E2E Bike').name

test('quote link: the customer accepts without signing in', async ({ page, api, browser }) => {
  const bike = await bikeOf(page)
  offset += 4
  const { quote } = await api('quote.create_quote', { customer: 'E2E Customer', rental_item: bike, from_datetime: `${day(offset)} 10:00:00`, to_datetime: `${day(offset + 2)} 10:00:00` })
  const sent = await api('quote.send_quote', { quote })
  const ctx = await browser.newContext()
  const guest = await ctx.newPage()
  await guest.route('**/socket.io/**', (route) => route.abort())
  await guest.goto(new URL(sent.link).pathname)
  await expect(guest.getByTestId('ql-status')).toContainText('Sent')
  await shot(guest, 'quote-link-sent-f019')
  await guest.getByTestId('ql-accept').click()
  await expect(guest.getByTestId('ql-done')).toBeVisible()
  await shot(guest, 'quote-link-accepted-f019')
  await guest.goto('/rental/quote/not-a-real-token')
  await expect(guest.getByTestId('ql-error')).toBeVisible()
  await ctx.close()
})

test('portal booking: payment plan and add-on shop', async ({ page, api, browser }) => {
  const bike = await bikeOf(page)
  offset += 4
  const ctx = await browser.newContext()
  const me = await ctx.newPage()
  await me.route('**/socket.io/**', (route) => route.abort())
  expect((await me.request.post('/api/method/login', { data: LOGIN })).ok()).toBeTruthy()
  let csrf = 'test'
  const post = async (method, data) => {
    const res = await me.request.post(`/api/method/frappe_rental.api.${method}`, { data, headers: { 'X-Frappe-CSRF-Token': csrf } })
    expect(res.ok(), await res.text()).toBeTruthy()
    return (await res.json()).message
  }
  const started = await post('checkout.start', { booking: JSON.stringify({ item: bike, from_datetime: `${day(offset)} 10:00:00`, to_datetime: `${day(offset + 3)} 10:00:00`, details: {} }) })
  const name = started.name
  csrf = started.csrf_token || csrf // finishing is not a guest call, so it needs the real token
  await post('checkout.finish', { name })
  await api('payment_plan.create_plan', { booking: name, count: 3, first_due: day(offset - 10) })
  await me.goto(`/rental/my-bookings/${name}`)
  await expect(me.getByTestId('mb-plan-row')).toHaveCount(3)
  await expect(me.getByTestId('mb-addon')).toContainText('E2E Helmet')
  await me.getByTestId('mb-addon').getByRole('button', { name: 'Add' }).click()
  await expect(me.getByTestId('mb-addon-bought')).toContainText('Add-on: E2E Helmet')
  await shot(me, 'my-booking-plan-addons-f082')
  await ctx.close()
})

test('undo toast: a cancelled gift card can be brought back', async ({ page, api }) => {
  const { code } = await api('gift_card.issue_card', { amount: 20 })
  await page.goto('/rental/gift-cards')
  const row = page.getByTestId('gc-row').filter({ hasText: code })
  await row.getByTestId('gc-cancel').click()
  await expect(page.getByTestId('undo-toast')).toContainText('Gift card cancelled')
  await shot(page, 'undo-toast-f103')
  await page.getByTestId('undo-button').click()
  await expect(row).toContainText('Active')
  await row.getByTestId('gc-cancel').click()
  await expect(row).toContainText('Cancelled', { timeout: 15000 }) // the toast times out and the cancel goes through
})
