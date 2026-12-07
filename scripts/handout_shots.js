#!/usr/bin/env node
// Takes the handout figures from the running app (F307): one PNG per figure and language in docs/handouts/figures/.
//   scripts/cloud-bench.sh handouts 16                         # clean Nile Rentals site on :8000
//   node scripts/handout_shots.js [--base http://127.0.0.1:8000] [--lang en|ar] [--only id,id]
// docs/handouts/figures.json lists id, route, caption and optional: steps (click, fill, pick, choose, type, wait), focus
// (elements to number and crop around: {text} {sel} {ph} {label}; pad), marks, clip, size [w,h]. All handouts use the
// English UI; `--lang ar` switches the Administrator to Arabic for the run and back. Re-run any time the UI changes; `--only` redoes single figures.
const fs = require('fs')
const path = require('path')
const { chromium } = require('playwright')

const args = process.argv.slice(2)
const opt = (name, dflt) => (args.includes(`--${name}`) ? args[args.indexOf(`--${name}`) + 1] : dflt)
const base = opt('base', 'http://127.0.0.1:8000')
const langs = [opt('lang', 'en')] // handouts always show the English UI (Bishoy, 2026-12-07); --lang ar stays for experiments
const only = opt('only') ? opt('only').split(',') : null
const user = process.env.ADMIN_USER || 'Administrator'
const password = process.env.ADMIN_PASSWORD || 'admin'
const dir = path.join(__dirname, '..', 'docs', 'handouts', 'figures')
const figures = JSON.parse(fs.readFileSync(path.join(dir, '..', 'figures.json'), 'utf8')).filter((f) => !only || only.includes(f.id))

async function api(page, method, body) {
  const res = await page.request.post(`/api/method/${method}`, { data: body, headers: { 'X-Frappe-CSRF-Token': 'test' } })
  if (!res.ok()) throw new Error(`${method}: ${res.status()} ${await res.text()}`)
  return (await res.json()).message
}

// '{+14d 10:00}' becomes a datetime-local value 14 days from today, so figures stay current
const when = (v) =>
  String(v).replace(/\{\+(\d+)d (\d\d:\d\d)\}/g, (_, d, t) => {
    const x = new Date(Date.now() + Number(d) * 86400000)
    return `${x.toISOString().slice(0, 10)}T${t}`
  })
// FormControl puts its test id on the control itself or on a wrapper
const control = (page, id, tag) => page.locator(`${tag}[data-testid="${id}"], [data-testid="${id}"] ${tag}`).first()
async function choose(page, id, option) {
  await page.locator(`[data-testid="${id}"][role="combobox"], [data-testid="${id}"] [role="combobox"]`).first().click()
  await page.getByRole('option', { name: option, exact: true }).click()
}
async function pick(page, id, text) {
  await control(page, id, 'input').fill(text)
  await page.getByRole('option', { name: new RegExp(text) }).first().click()
}

// '{booking:Omar Khaled}' in a route becomes the name of that customer's booking, so ids never go stale
async function resolve(page, route) {
  const m = /\{booking:([^}]+)\}/.exec(route)
  if (!m) return route
  const q = new URLSearchParams({ doctype: 'Rental Booking', filters: JSON.stringify({ customer: m[1] }), fields: '["name"]', order_by: 'creation desc', limit_page_length: '1' })
  const res = await page.request.get(`/api/method/frappe.client.get_list?${q}`)
  const rows = (await res.json()).message || []
  if (!rows.length) throw new Error(`no booking for ${m[1]}`)
  return route.replace(m[0], rows[0].name)
}

// focus: number the elements, return their union box so the figure can be cropped around them
async function focusBox(page, focus, pad = 80) {
  const box = await page.evaluate((focus) => {
    const find = (m) => {
      if (m.sel) return document.querySelector(m.sel)
      if (m.ph) return document.querySelector(`[placeholder="${m.ph}"]`)
      if (m.label) {
        const ls = [...document.querySelectorAll('label,span,div,p')].filter((e) => e.offsetParent !== null && e.children.length < 2 && /^[^\n]{1,40}$/.test(e.textContent.trim()) && e.textContent.trim().replace(/\s*\*$/, '') === m.label)
        const l = ls[m.nth || 0]
        return l && (l.closest('label') || l.parentElement)
      }
      const els = [...document.querySelectorAll('button,a,label,th,td,h1,h2,h3,span,div,li,b')].filter((e) => e.children.length < 3 && e.offsetParent !== null)
      const exact = els.filter((e) => e.textContent.trim() === m.text)
      const all = exact.length ? exact : els.filter((e) => e.textContent.trim().startsWith(m.text) && e.textContent.trim().length < m.text.length + 12)
      return all[m.nth || 0] || null
    }
    let x1 = 1e9, y1 = 1e9, x2 = 0, y2 = 0
    focus.forEach((m, n) => {
      const el = find(m)
      if (!el) throw new Error(`focus target not found: ${JSON.stringify(m)}`)
      const r = el.getBoundingClientRect()
      x1 = Math.min(x1, r.left); y1 = Math.min(y1, r.top); x2 = Math.max(x2, r.right); y2 = Math.max(y2, r.bottom)
      const o = document.createElement('div')
      o.style.cssText = `position:fixed;z-index:99998;left:${r.left - 3}px;top:${r.top - 3}px;width:${r.width + 6}px;height:${r.height + 6}px;border:2px solid #0ea5e9;border-radius:6px;pointer-events:none`
      document.body.appendChild(o)
      if (focus.length > 1 || m.badge) {
        const d = document.createElement('div')
        d.textContent = String(n + 1)
        d.style.cssText = `position:fixed;z-index:99999;left:${r.left - 12}px;top:${r.top - 12}px;width:22px;height:22px;border-radius:50%;background:#0ea5e9;color:#0b1220;font:800 12px/22px Inter,sans-serif;text-align:center;box-shadow:0 0 0 3px #fff,0 2px 6px rgba(0,0,0,.4)`
        document.body.appendChild(d)
      }
    })
    return { x1, y1, x2, y2, w: window.innerWidth, h: window.innerHeight }
  }, focus)
  const minW = 1040, minH = 400
  let w = Math.max(minW, box.x2 - box.x1 + pad * 2), h = Math.max(minH, box.y2 - box.y1 + pad * 1.6 + 30)
  let x = (box.x1 + box.x2) / 2 - w / 2, y = (box.y1 + box.y2) / 2 - h / 2
  w = Math.min(w, box.w); h = Math.min(h, box.h)
  x = Math.max(0, Math.min(x, box.w - w)); y = Math.max(0, Math.min(y, box.h - h))
  return { x, y, width: w, height: h }
}

const badge = (page, marks) =>
  page.evaluate((marks) => {
    marks.forEach((m, n) => {
      const el = (m.sel && document.querySelector(m.sel)) || [...document.querySelectorAll('button,a,label,th,span,div')].find((e) => e.children.length < 3 && m.texts.includes(e.textContent.trim()))
      if (!el) throw new Error(`mark target not found: ${m.sel || m.texts}`)
      const r = el.getBoundingClientRect()
      const d = document.createElement('div')
      d.textContent = String(m.n || n + 1)
      d.style.cssText = `position:fixed;z-index:99999;left:${r.left - 10}px;top:${r.top - 10}px;width:22px;height:22px;border-radius:50%;background:#0ea5e9;color:#0b1220;font:800 12px/22px Inter,sans-serif;text-align:center;box-shadow:0 0 0 3px #fff,0 2px 6px rgba(0,0,0,.4)`
      document.body.appendChild(d)
      const o = document.createElement('div')
      o.style.cssText = `position:fixed;z-index:99998;left:${r.left - 3}px;top:${r.top - 3}px;width:${r.width + 6}px;height:${r.height + 6}px;border:2px solid #0ea5e9;border-radius:6px`
      document.body.appendChild(o)
    })
  }, marks)

async function shoot(browser, lang) {
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 800 }, deviceScaleFactor: 1.5, baseURL: base, locale: lang === 'ar' ? 'ar-EG' : 'en-US', timezoneId: 'Africa/Cairo' })
  const page = await ctx.newPage()
  await page.route('**/socket.io/**', (r) => r.abort())
  await page.route('**/favicon.ico', (r) => r.abort())
  const login = await page.request.post('/api/method/login', { data: { usr: user, pwd: password } })
  if (!login.ok()) throw new Error('login failed')
  await api(page, 'frappe.client.set_value', { doctype: 'User', name: user, fieldname: 'language', value: lang })
  try {
    for (const f of figures) {
      const [w, h] = f.size || [1280, 800]
      await page.setViewportSize({ width: w, height: h })
      await page.goto(await resolve(page, f.route))
      await page.waitForLoadState('networkidle')
      for (const s of f.steps || []) {
        if (s.click) await page.locator(s.click).first().click()
        else if (s.fill) await page.locator(s.fill[0]).first().fill(when(s.fill[1]))
        else if (s.pick) await pick(page, s.pick[0], s.pick[1])
        else if (s.choose) await choose(page, s.choose[0], s.choose[1])
        else if (s.type) await control(page, s.type[0], 'input').fill(when(s.type[1]))
        else if (s.select) await page.locator(s.select[0]).first().selectOption(s.select[1])
        else if (s.press) await page.keyboard.press(s.press)
        else if (s.goto) await page.goto(s.goto)
        else if (s.view) await page.getByText(s.view, { exact: true }).first().scrollIntoViewIfNeeded()
        else if (s.wait) await page.waitForTimeout(s.wait)
        else if (s.waitFor) await page.locator(s.waitFor).first().waitFor()
        await page.waitForLoadState('networkidle')
      }
      await page.waitForTimeout(250)
      const clip = f.focus ? await focusBox(page, f.focus, f.pad) : null
      if (f.marks) await badge(page, f.marks.map((m) => ({ ...m, texts: [].concat(m.text || []) })))
      const file = path.join(dir, `${f.id}.${lang}.png`)
      if (clip) await page.screenshot({ path: file, clip })
      else if (f.clip) await page.locator(f.clip).first().screenshot({ path: file })
      else await page.screenshot({ path: file })
      console.log(`${lang} ${f.id}`)
    }
  } finally {
    // after page loads the session's CSRF token is a real one: read it from the page, not the dev-server placeholder
    const token = await page.evaluate(() => window.csrf_token || (window.frappe && window.frappe.csrf_token))
    await page.request.post('/api/method/frappe.client.set_value', {
      data: { doctype: 'User', name: user, fieldname: 'language', value: 'en' },
      headers: { 'X-Frappe-CSRF-Token': token || 'test' },
    })
    await ctx.close()
  }
}

;(async () => {
  const browser = await chromium.launch()
  for (const lang of langs) await shoot(browser, lang)
  await browser.close()
})().catch((e) => {
  console.error(e)
  process.exit(1)
})
