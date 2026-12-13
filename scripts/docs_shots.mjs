// Regenerates screens/ and the course figures from a running demo site, always with the English UI.
//   scripts/cloud-bench.sh demo 16 && (serve) && cd e2e && node ../scripts/docs_shots.mjs
// One full-page PNG per sidebar entry in frontend/src/nav.js, named by the entry's URL slug.
import fs from 'node:fs'
import path from 'node:path'
import { createRequire } from 'node:module'
const require = createRequire(path.resolve(process.cwd(), 'package.json'))
const { chromium } = require('@playwright/test')
const root = path.resolve(import.meta.dirname, '..')
const base = process.env.BASE_URL || 'http://127.0.0.1:8000'
const out = process.env.SHOTS_DIR || path.join(root, 'screens')
const nav = fs.readFileSync(path.join(root, 'frontend/src/nav.js'), 'utf8')
const labels = [...nav.matchAll(/label: '([^']+)', route/g)].map((m) => m[1])
const slug = (s) => s.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '')
fs.mkdirSync(out, { recursive: true })
const browser = await chromium.launch({ executablePath: process.env.PW_CHROMIUM || undefined })
const ctx = await browser.newContext({ viewport: { width: 1366, height: 820 }, locale: 'en-US', deviceScaleFactor: 1 })
await ctx.route('**/socket.io/**', (r) => r.abort())
await ctx.route('**/favicon.ico', (r) => r.abort())
const page = await ctx.newPage()
const res = await page.request.post(`${base}/api/method/login`, { data: { usr: 'Administrator', pwd: process.env.ADMIN_PASSWORD || 'admin' } })
if (!res.ok()) throw new Error('login failed')
await page.addInitScript(() => localStorage.setItem('rental-tour-done', '1'))
let bad = 0
for (const l of labels) {
  const errors = []
  const h = (e) => errors.push(e.message)
  page.on('pageerror', h)
  await page.goto(`${base}/rental/${slug(l)}`)
  await page.waitForLoadState('networkidle').catch(() => {})
  await page.waitForTimeout(400)
  await page.screenshot({ path: path.join(out, `app-${slug(l)}.png`) })
  page.off('pageerror', h)
  if (errors.length) { bad++; console.log('ERR', l, errors[0]) } else console.log('ok ', l)
}
await browser.close()
process.exit(bad ? 1 : 0)
