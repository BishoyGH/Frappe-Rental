#!/usr/bin/env node
// Builds the Markdown handouts (F306): docs/handouts/content/<id>.js -> build/handouts/frappe-rental-<id>-<en|ar>.md
//   node scripts/build_handouts.js [--only level1] [--lang en|ar] [--out dir]
// Figures (docs/handouts/figures/*.en.png, from scripts/handout_shots.js) are copied to <out>/figures/. PDF output was dropped.
const fs = require('fs')
const path = require('path')
const { make } = require('../docs/handouts/lib/components')

const ROOT = path.join(__dirname, '..')
const HANDOUTS = path.join(ROOT, 'docs', 'handouts')
const args = process.argv.slice(2)
const opt = (name, dflt) => (args.includes(`--${name}`) ? args[args.indexOf(`--${name}`) + 1] : dflt)
const only = opt('only')
const langs = opt('lang') ? [opt('lang')] : ['en', 'ar']
const out = path.resolve(opt('out', path.join(ROOT, 'build', 'handouts')))
const figDir = path.join(HANDOUTS, 'figures')
const figures = Object.fromEntries(JSON.parse(fs.readFileSync(path.join(HANDOUTS, 'figures.json'), 'utf8')).map((f) => [f.id, f]))

function build(doc, lang) {
  const c = make(lang, figures, figDir)
  const { t, label } = c
  const toc = doc.chapters.map((ch, n) => `${n + 1}. ${t(ch.title)}`).join('\n')
  const body = `# ${t(doc.title).replace(/<\/?em>/g, '')}\n\n${t(doc.subtitle)}\n\n**${t(doc.badge)}**\n\n## ${label('Contents', 'المحتويات')}\n\n${toc}\n\n` + doc.chapters.map((ch, n) => c.chapter(ch, n + 1)).join('\n\n')
  return lang === 'ar' ? `<div dir="rtl" lang="ar">\n\n${body}\n\n</div>\n` : body + '\n'
}

fs.mkdirSync(path.join(out, 'figures'), { recursive: true })
for (const f of fs.readdirSync(figDir)) if (f.endsWith('.en.png')) fs.copyFileSync(path.join(figDir, f), path.join(out, 'figures', f))
const ids = fs.readdirSync(path.join(HANDOUTS, 'content')).filter((f) => f.endsWith('.js')).map((f) => f.slice(0, -3)).filter((id) => !only || id === only)
for (const id of ids) {
  const doc = require(path.join(HANDOUTS, 'content', id))
  for (const lang of langs) {
    const dest = path.join(out, `frappe-rental-${id}-${lang}.md`)
    fs.writeFileSync(dest, build(doc, lang))
    console.log(path.relative(ROOT, dest))
  }
}
