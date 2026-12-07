// HTML blocks for the handouts. Every text is a string (same in both languages) or [english, arabic].
// Inline markup: **bold** and `code`. Blocks are plain objects, see docs/handouts/README.md.
const fs = require('fs')
const path = require('path')

const esc = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
const inline = (s) => esc(s).replace(/\*\*(.+?)\*\*/g, '<b>$1</b>').replace(/`(.+?)`/g, '<code>$1</code>')

function make(lang, figures, figDir) {
  const t = (v) => (Array.isArray(v) ? v[lang === 'ar' ? 1 : 0] : v ?? '')
  const i = (v) => inline(t(v))
  let figNo = 0
  const label = (en, ar) => (lang === 'ar' ? ar : en)

  const fig = (id, size) => {
    const meta = figures[id]
    if (!meta) throw new Error(`figure "${id}" is not in figures.json`)
    const file = `${id}.en.png` // the English UI in every language
    if (!fs.existsSync(path.join(figDir, file))) throw new Error(`figure image for "${id}" is missing: run scripts/handout_shots.js`)
    figNo += 1
    return `<figure><div class="frame ${size ? 'fig-' + size : ''}"><div class="bar"><i></i><i></i><i></i></div><img src="../figures/${file}"></div><figcaption><b>${label('Figure', 'الشكل')} ${figNo}.</b> ${i(meta.caption)}</figcaption></figure>`
  }

  const cell = (v, k) => `<td${k === 'num' ? ' class="num"' : ''}>${i(v)}</td>`
  const blocks = {
    p: (b) => `<p${b.lead ? ' class="lead"' : ''}>${i(b.text)}</p>`,
    h: (b) => `<h3>${i(b.text)}</h3>`,
    ul: (b) => `<ul>${b.items.map((x) => `<li>${i(x)}</li>`).join('')}</ul>`,
    steps: (b) => `<ol class="steps">${b.items.map((s) => `<li><div>${s.title ? `<b class="t">${i(s.title)}</b>` : ''}${i(s.text || '')}</div></li>`).join('')}</ol>`,
    fig: (b) => fig(b.id, b.size),
    tip: (b) => `<div class="box tip"><span class="h">${b.title ? i(b.title) : label('Tip', 'نصيحة')}</span>${i(b.text)}</div>`,
    warn: (b) => `<div class="box warn"><span class="h">${b.title ? i(b.title) : label('Careful', 'انتبه')}</span>${i(b.text)}</div>`,
    check: (b) => `<div class="box check"><span class="h">${b.title ? i(b.title) : label('Check yourself', 'اختبر نفسك')}</span>${i(b.text)}</div>`,
    note: (b) => `<div class="box note"><span class="h">${b.title ? i(b.title) : label('Good to know', 'من المفيد أن تعرف')}</span>${i(b.text)}</div>`,
    example: (b) => `<div class="box example"><span class="h">${b.title ? i(b.title) : label('Worked example', 'مثال محلول')}</span>${Array.isArray(b.lines) ? b.lines.map((l) => `<div>${i(l)}</div>`).join('') : i(b.text)}</div>`,
    table: (b) => {
      const head = Array.isArray(b.head[0]) || typeof b.head[0] === 'string' ? b.head : b.head
      const kinds = b.kinds || []
      return `<div class="tbl">${b.title ? `<div class="cap">${i(b.title)}</div>` : ''}<table><thead><tr>${head.map((h, n) => `<th${kinds[n] === 'num' ? ' class="num"' : ''}>${i(h)}</th>`).join('')}</tr></thead><tbody>${b.rows.map((r) => `<tr>${r.map((c, n) => cell(c, kinds[n])).join('')}</tr>`).join('')}</tbody></table></div>`
    },
    checklist: (b) => `<ul class="cl">${b.items.map((x) => `<li>${i(x)}</li>`).join('')}</ul>`,
    two: (b) => `<div class="two">${b.cols.map((col) => `<div>${col.map(render).join('')}</div>`).join('')}</div>`,
    gloss: (b) => `<dl class="gloss">${b.terms.map(([w, d]) => `<div><dt>${i(w)}</dt><dd>${i(d)}</dd></div>`).join('')}</dl>`,
  }
  const render = (b) => {
    if (!blocks[b.t]) throw new Error(`unknown block type "${b.t}"`)
    return blocks[b.t](b)
  }

  // a chapter is one page (blocks) or several (pages: [{title, blocks}]); each page gets its own banner
  const chapter = (c, n, level) => {
    const pages = c.pages || [{ title: c.title, blocks: c.blocks }]
    return pages
      .map((p, k) => {
        const kicker = pages.length > 1 ? `${i(c.kicker || '')} · ${label('page', 'صفحة')} ${k + 1}/${pages.length}` : i(c.kicker || '')
        return `<section class="chapter"${k === 0 ? ` id="${c.id}"` : ''}>${k === 0 ? `<span class="tok">⟦${c.id}⟧</span>` : ''}<div class="banner"><div class="num">${n}</div><div><div class="kicker">${kicker}</div><h2>${i(p.title)}</h2></div><span class="lvl">${i(level)}</span></div>${p.blocks.map(render).join('')}</section>`
      })
      .join('')
  }

  return { t, i, render, chapter, label }
}

module.exports = { make, esc, inline }
