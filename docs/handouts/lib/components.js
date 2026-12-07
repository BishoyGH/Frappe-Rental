// HTML blocks for the handouts. Every text is a string (same in both languages) or [english, arabic].
// Inline markup: **bold** and `code`. Blocks are plain objects, see docs/handouts/README.md.
const fs = require('fs')
const path = require('path')
const { tech } = require('./tech')

const esc = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
const inline = (s) => esc(s).replace(/\*\*(.+?)\*\*/g, '<b>$1</b>').replace(/`(.+?)`/g, '<code>$1</code>')

function make(lang, figures, figDir) {
  const t = (v) => (Array.isArray(v) ? (lang === 'ar' ? tech(v[1]) : v[0]) : v ?? '')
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

  // a chapter starts with a banner; its parts (pages: [{title, blocks}]) follow as headed sections that flow on,
  // so pages fill up instead of ending early (Bishoy, 2026-12-07: quality and dense pages, not page count)
  const chapter = (c, n, level) => {
    const pages = c.pages || [{ title: c.title, blocks: c.blocks }]
    const first = pages[0]
    const rest = pages.slice(1)
    return `<section class="chapter" id="${c.id}"><span class="tok">⟦${c.id}⟧</span><div class="banner"><div class="num">${n}</div><div><div class="kicker">${i(c.kicker || '')}</div><h2>${i(c.title)}</h2></div><span class="lvl">${i(level)}</span></div>${pages.length > 1 ? `<h2 class="step">${i(first.title)}</h2>` : ''}${first.blocks.map(render).join('')}${rest.map((p) => `<h2 class="step">${i(p.title)}</h2>${p.blocks.map(render).join('')}`).join('')}</section>`
  }

  // the same content as Markdown (F306): figures link to figures/<id>.en.png next to the file
  const md = (b) => {
    const m = (v) => t(v).replace(/\n/g, ' ')
    switch (b.t) {
      case 'p': return m(b.text) + '\n'
      case 'h': return `#### ${m(b.text)}\n`
      case 'ul': return b.items.map((x) => `- ${m(x)}`).join('\n') + '\n'
      case 'steps': return b.items.map((x, n) => `${n + 1}. ${x.title ? `**${m(x.title)}** ` : ''}${m(x.text || '')}`).join('\n') + '\n'
      case 'fig': { const meta = figures[b.id]; return `![${m(meta.caption)}](figures/${b.id}.en.png)\n\n*${m(meta.caption)}*\n` }
      case 'tip': case 'warn': case 'check': case 'note': return `> **${b.title ? m(b.title) : { tip: label('Tip', 'نصيحة'), warn: label('Careful', 'انتبه'), check: label('Check yourself', 'اختبر نفسك'), note: label('Good to know', 'من المفيد أن تعرف') }[b.t]}.** ${m(b.text)}\n`
      case 'example': return `> **${b.title ? m(b.title) : label('Worked example', 'مثال محلول')}**\n` + (Array.isArray(b.lines) ? b.lines.map((l) => `> - ${m(l)}`).join('\n') : `> ${m(b.text)}`) + '\n'
      case 'table': return (b.title ? `**${m(b.title)}**\n\n` : '') + `| ${b.head.map(m).join(' | ')} |\n|${b.head.map(() => '---').join('|')}|\n` + b.rows.map((r) => `| ${r.map(m).join(' | ')} |`).join('\n') + '\n'
      case 'checklist': return b.items.map((x) => `- [ ] ${m(x)}`).join('\n') + '\n'
      case 'two': return b.cols.map((col) => col.map(md).join('\n')).join('\n')
      case 'gloss': return b.terms.map(([w, d]) => `- **${m(w)}**: ${m(d)}`).join('\n') + '\n'
      default: return ''
    }
  }
  const mdChapter = (c, n) => {
    const pages = c.pages || [{ title: c.title, blocks: c.blocks }]
    return `## ${n}. ${t(c.title)}\n\n` + pages.map((p, k) => (pages.length > 1 ? `### ${t(p.title)}\n\n` : '') + p.blocks.map(md).join('\n')).join('\n')
  }

  return { t, i, render, chapter, label, md, mdChapter }
}

module.exports = { make, esc, inline }
