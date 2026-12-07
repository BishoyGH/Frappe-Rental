// Markdown blocks for the handouts. Every text is a string (same in both languages) or [english, arabic].
// Arabic text goes through tech.js so the app's technical words stay in English.
const fs = require('fs')
const path = require('path')
const { tech } = require('./tech')

function make(lang, figures, figDir) {
  const t = (v) => (Array.isArray(v) ? (lang === 'ar' ? tech(v[1]) : v[0]) : v ?? '')
  const label = (en, ar) => (lang === 'ar' ? ar : en)
  const m = (v) => t(v).replace(/\n/g, ' ')
  const heads = { tip: label('Tip', 'نصيحة'), warn: label('Careful', 'انتبه'), check: label('Check yourself', 'اختبر نفسك'), note: label('Good to know', 'من المفيد أن تعرف') }

  const md = (b) => {
    switch (b.t) {
      case 'p': return m(b.text) + '\n'
      case 'h': return `#### ${m(b.text)}\n`
      case 'ul': return b.items.map((x) => `- ${m(x)}`).join('\n') + '\n'
      case 'steps': return b.items.map((x, n) => `${n + 1}. ${x.title ? `**${m(x.title)}** ` : ''}${m(x.text || '')}`).join('\n') + '\n'
      case 'fig': {
        const meta = figures[b.id]
        if (!meta) throw new Error(`figure "${b.id}" is not in figures.json`)
        if (!fs.existsSync(path.join(figDir, `${b.id}.en.png`))) throw new Error(`figure image for "${b.id}" is missing: run scripts/handout_shots.js`)
        return `![${m(meta.caption)}](figures/${b.id}.en.png)\n\n*${m(meta.caption)}*\n` // the English UI in every language
      }
      case 'tip': case 'warn': case 'check': case 'note': return `> **${b.title ? m(b.title) : heads[b.t]}.** ${m(b.text)}\n`
      case 'example': return `> **${b.title ? m(b.title) : label('Worked example', 'مثال محلول')}**\n` + (Array.isArray(b.lines) ? b.lines.map((l) => `> - ${m(l)}`).join('\n') : `> ${m(b.text)}`) + '\n'
      case 'table': return (b.title ? `**${m(b.title)}**\n\n` : '') + `| ${b.head.map(m).join(' | ')} |\n|${b.head.map(() => '---').join('|')}|\n` + b.rows.map((r) => `| ${r.map(m).join(' | ')} |`).join('\n') + '\n'
      case 'checklist': return b.items.map((x) => `- [ ] ${m(x)}`).join('\n') + '\n'
      case 'two': return b.cols.map((col) => col.map(md).join('\n')).join('\n')
      case 'gloss': return b.terms.map(([w, d]) => `- **${m(w)}**: ${m(d)}`).join('\n') + '\n'
      default: throw new Error(`unknown block type "${b.t}"`)
    }
  }
  const chapter = (c, n) => {
    const pages = c.pages || [{ title: c.title, blocks: c.blocks }]
    return `## ${n}. ${t(c.title)}\n\n` + pages.map((p) => (pages.length > 1 ? `### ${t(p.title)}\n\n` : '') + p.blocks.map(md).join('\n')).join('\n')
  }
  return { t, label, chapter }
}

module.exports = { make }
