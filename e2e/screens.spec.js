// F201: visits every main screen, fails on page errors, and saves a screenshot per screen.
// Screenshots go to e2e/screens/<name>-<frappe major>.png and are uploaded by CI so v15 and v16 can be compared by eye.
// Pixel baselines are not asserted: fonts and data differ per host, so a baseline would flake.
import { expect, test } from './fixtures.js'

const MAJOR = process.env.FRAPPE_MAJOR || 'dev'
const SCREENS = {
  bookings: '/rental/bookings',
  calendar: '/rental/calendar',
  handovers: '/rental/handovers',
  'today-board': '/rental/today-board',
  'billing-calendar': '/rental/billing-calendar',
  'write-off': '/rental/write-off',
  quotes: '/rental/quotes',
  'gift-cards': '/rental/gift-cards',
  reviews: '/rental/reviews',
  'activity-feed': '/rental/activity-feed',
  'unit-expiry': '/rental/unit-expiry',
  audit: '/rental/audit-trail',
  'notification-log': '/rental/notification-log',
  'bulk-price': '/rental/bulk-price',
  'price-changes': '/rental/price-changes',
  'price-simulator': '/rental/price-simulator',
  'margin-per-unit': '/rental/margin-per-unit',
  'price-vs-demand': '/rental/price-vs-demand',
  'report-builder': '/rental/report-builder',
  housekeeping: '/rental/housekeeping',
  'document-verification': '/rental/document-verification',
  'customer-issues': '/rental/customer-issues',
  'system-status': '/rental/system-status',
}

for (const [name, path] of Object.entries(SCREENS)) {
  test(`screen ${name} renders`, async ({ page }) => {
    const errors = []
    page.on('pageerror', (e) => errors.push(e.message))
    await page.goto(path)
    await page.waitForLoadState('networkidle')
    await expect(page.locator('#app')).not.toBeEmpty()
    await page.screenshot({ path: `screens/${name}-${MAJOR}.png`, fullPage: true })
    expect(errors).toEqual([])
  })
}
