#!/usr/bin/env node
// Builds the handout PDFs (F306): docs/handouts/content/<id>.js -> HTML -> PDF with the pre-installed Playwright.
//   node scripts/build_handouts.js [--only level1] [--lang en|ar] [--theme midnight] [--out dir]
// Needs figures from scripts/handout_shots.js and `pdftotext` (poppler) for the contents page numbers.
// Layout: A4, running footer and "Page n of N" from CSS margin boxes, contents page with real page numbers (two passes).
const fs = require('fs')
const path = require('path')
const { execFileSync } = require('child_process')
const { chromium } = require('playwright')
const { make, esc } = require('../docs/handouts/lib/components')
const { css, loadTheme } = require('../docs/handouts/lib/styles')

const ROOT = path.join(__dirname, '..')
const HANDOUTS = path.join(ROOT, 'docs', 'handouts')
const args = process.argv.slice(2)
const opt = (name, dflt) => (args.includes(`--${name}`) ? args[args.indexOf(`--${name}`) + 1] : dflt)
const only = opt('only')
const langs = opt('lang') ? [opt('lang')] : ['en', 'ar']
const themeName = opt('theme', 'midnight')
const out = path.resolve(opt('out', path.join(ROOT, 'build', 'handouts')))
const buildDir = path.join(HANDOUTS, '_build')

const figures = Object.fromEntries(JSON.parse(fs.readFileSync(path.join(HANDOUTS, 'figures.json'), 'utf8')).map((f) => [f.id, f]))

function html(doc, lang, theme, pages) {
  const c = make(lang, figures, path.join(HANDOUTS, 'figures'))
  const { t, i, label } = c
  const dir = lang === 'ar' ? 'rtl' : 'ltr'
  const level = doc.level
  const chapters = doc.chapters
  const toc = `<section class="chapter" id="contents"><div class="banner"><div class="num">☰</div><div><div class="kicker">${label('Start here', 'ابدأ من هنا')}</div><h2>${label('Contents', 'المحتويات')}</h2></div></div>
  <ol class="toc">${chapters
    .map((ch, n) => `<li><span class="n">${n + 1}</span><b>${i(ch.title)}</b><span class="d">${i(ch.summary || '')}</span><span class="p">${pages ? pages[ch.id] || '' : ''}</span></li>`)
    .join('')}</ol>${(doc.intro || []).map(c.render).join('')}</section>`
  const cover = `<section class="cover"><div class="ring r1"></div><div class="ring r2"></div><div class="ring r3"></div>
    <div class="brand"><div class="logo">R</div>Frappe Rental</div>
    <div class="badge">${i(doc.badge)}</div><h1>${i(doc.title).replace(/&lt;em&gt;/g, '<em>').replace(/&lt;\/em&gt;/g, '</em>')}</h1><p class="lead">${i(doc.subtitle)}</p>
    <div class="shot"><img src="../figures/${doc.coverFigure}.${fs.existsSync(path.join(HANDOUTS, 'figures', `${doc.coverFigure}.${lang}.png`)) ? lang : 'en'}.png"></div>
    <div class="inside"><b>${label('Inside', 'في هذا الدليل')}</b>${chapters.map((ch, n) => `<span>${n + 1} ${i(ch.short || ch.title)}</span>`).join('')}</div></section>`
  const body = chapters.map((ch, n) => c.chapter(ch, n + 1, level)).join('\n')
  const footLeft = `${t(doc.footer)}`
  const footRight = lang === 'ar' ? '"صفحة " counter(page) " من " counter(pages)' : '"Page " counter(page) " of " counter(pages)'
  return `<!doctype html><html lang="${lang}" dir="${dir}"><head><meta charset="utf-8"><title>${esc(t(doc.title))}</title>
<style>${css(theme, lang)}
:root{--foot-left:"${t(doc.footer).replace(/"/g, '')}";--foot-right:${footRight}}</style></head><body>${cover}${toc}${(doc.pre || []).map((b) => c.render(b)).join('')}${body}</body></html>`
}

// Markdown twin of every PDF; figures are copied next to it (out/figures/)
function writeMarkdown(doc, lang, dest) {
  const c = make(lang, figures, path.join(HANDOUTS, 'figures'))
  const { t } = c
  const dir = path.join(path.dirname(dest), 'figures')
  fs.mkdirSync(dir, { recursive: true })
  for (const f of fs.readdirSync(path.join(HANDOUTS, 'figures'))) if (f.endsWith('.en.png')) fs.copyFileSync(path.join(HANDOUTS, 'figures', f), path.join(dir, f))
  const toc = doc.chapters.map((ch, n) => `${n + 1}. ${t(ch.title)}`).join('\n')
  const body = `# ${t(doc.title).replace(/<\/?em>/g, '')}\n\n${t(doc.subtitle)}\n\n**${t(doc.badge)}**\n\n${c.label('Contents', 'المحتويات')}\n\n${toc}\n\n` + doc.chapters.map((ch, n) => c.mdChapter(ch, n + 1)).join('\n\n')
  fs.writeFileSync(dest, lang === 'ar' ? `<div dir="rtl" lang="ar">\n\n${body}\n\n</div>\n` : body + '\n')
}

async function pdf(browser, file, dest, lang) {
  const page = await browser.newPage()
  await page.goto('file://' + file)
  await page.evaluate(() => document.fonts.ready)
  await page.pdf({ path: dest, format: 'A4', printBackground: true, preferCSSPageSize: true })
  await page.close()
}

function pageOf(dest, ids) {
  const n = Number(/Pages:\s+(\d+)/.exec(execFileSync('pdfinfo', [dest]).toString())[1])
  const found = {}
  for (let p = 1; p <= n; p++) {
    const text = execFileSync('pdftotext', ['-f', String(p), '-l', String(p), dest, '-']).toString()
    for (const id of ids) if (!found[id] && text.includes(`⟦${id}⟧`)) found[id] = p
  }
  return { pages: found, count: n }
}

;(async () => {
  const theme = loadTheme(themeName)
  fs.mkdirSync(buildDir, { recursive: true })
  fs.mkdirSync(out, { recursive: true })
  const ids = fs.readdirSync(path.join(HANDOUTS, 'content')).filter((f) => f.endsWith('.js')).map((f) => f.slice(0, -3)).filter((id) => !only || id === only)
  const browser = await chromium.launch()
  for (const id of ids) {
    const doc = require(path.join(HANDOUTS, 'content', id))
    for (const lang of langs) {
      const file = path.join(buildDir, `${id}.${lang}.html`)
      const dest = path.join(out, `frappe-rental-${id}-${lang}.pdf`)
      fs.writeFileSync(file, html(doc, lang, theme, null))
      await pdf(browser, file, dest, lang)
      const first = pageOf(dest, doc.chapters.map((c) => c.id))
      fs.writeFileSync(file, html(doc, lang, theme, first.pages)) // second pass: the contents page now has numbers
      await pdf(browser, file, dest, lang)
      const second = pageOf(dest, doc.chapters.map((c) => c.id))
      writeMarkdown(doc, lang, dest.replace(/\.pdf$/, '.md'))
      console.log(`${path.relative(ROOT, dest)}: ${second.count} pages${JSON.stringify(first.pages) === JSON.stringify(second.pages) ? '' : ' (contents numbers moved, run again)'}`)
    }
  }
  await browser.close()
})().catch((e) => {
  console.error(e)
  process.exit(1)
})
