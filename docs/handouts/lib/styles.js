// CSS for every handout, generated from a theme file so a new theme is one JSON file (F306).
// Print notes: gradients sit on block backgrounds with print-color-adjust: exact. Gradient *text* (background-clip: text)
// prints flat in Chromium PDFs, so headings use a gradient band instead.
const fs = require('fs')
const path = require('path')

function fontFaces() {
  const d = '../fonts/'
  const f = (family, file, weight, range) =>
    `@font-face{font-family:'${family}';src:url('${d}${file}') format('woff2');font-weight:${weight};font-display:block;${range ? `unicode-range:${range};` : ''}}`
  const arabic = 'U+0600-06FF,U+0750-077F,U+FB50-FDFF,U+FE70-FEFF,U+200C-200F,U+2010-2011,U+204F,U+2E41,U+FE80-FEFC'
  return [
    ...[400, 600, 800].map((w) => f('Inter', `inter-latin-${w}-normal.woff2`, w)),
    ...[400, 700, 800].map((w) => f('Cairo', `cairo-arabic-${w}-normal.woff2`, w, arabic)),
    ...[400, 700, 800].map((w) => f('Cairo', `cairo-latin-${w}-normal.woff2`, w, 'U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+2000-206F,U+20AC,U+2122,U+2191,U+2193,U+2212,U+2215')),
  ].join('\n')
}

function loadTheme(name) {
  const file = path.join(__dirname, '..', 'theme', `${name}.json`)
  return JSON.parse(fs.readFileSync(file, 'utf8'))
}

function css(theme, lang) {
  const c = theme.color
  const g = theme.gradient
  const font = lang === 'ar' ? theme.font.arabic : theme.font.latin
  return `${fontFaces()}
:root{${Object.entries(c).map(([k, v]) => `--${k}:${v}`).join(';')};--band:${g.band};--accent:${g.accent}}
*{box-sizing:border-box;-webkit-print-color-adjust:exact;print-color-adjust:exact}
html{font-family:${font};font-size:10.2pt;line-height:1.55;color:var(--slate)}
body{margin:0}
@page{size:A4;margin:16mm 15mm 18mm;
  @bottom-left{content:var(--foot-left);font:8pt ${font};color:#64748b}
  @bottom-right{content:var(--foot-right);font:8pt ${font};color:#64748b}}
@page cover{margin:0;@bottom-left{content:none}@bottom-right{content:none}}
@page dark{margin:0;@bottom-left{content:none}@bottom-right{content:none}}
b,strong{color:var(--ink);font-weight:700}
code{font-family:'JetBrains Mono',monospace;font-size:.88em;background:var(--tint);border:1px solid var(--line);border-radius:4px;padding:0 .3em;color:var(--ink)}
.tok{font-size:2px;line-height:1px;color:#fff;display:block;height:1px}

/* cover */
.cover{page:cover;height:297mm;width:210mm;position:relative;overflow:hidden;background:${g.cover};color:#fff;padding:26mm 20mm 20mm;break-after:page}
.cover .ring{position:absolute;border-radius:50%;border:1.2mm solid rgba(56,189,248,.25)}
.cover .r1{width:150mm;height:150mm;inset-inline-end:-55mm;top:-40mm}
.cover .r2{width:100mm;height:100mm;inset-inline-end:-20mm;top:-5mm;border-color:rgba(56,189,248,.35)}
.cover .r3{width:220mm;height:220mm;inset-inline-start:-110mm;bottom:-130mm;border-color:rgba(255,255,255,.12)}
.cover .brand{position:relative;display:flex;align-items:center;gap:3mm;font-weight:800;font-size:12pt;letter-spacing:.02em}
.cover .logo{width:10mm;height:10mm;border-radius:2.5mm;background:var(--accent);display:grid;place-items:center;color:#0b1220;font-weight:800}
.cover .badge{position:relative;display:inline-block;margin-top:34mm;background:rgba(14,165,233,.18);border:.3mm solid rgba(56,189,248,.6);color:#bae6fd;border-radius:99px;padding:1.4mm 4.5mm;font-size:8.5pt;font-weight:600;letter-spacing:.08em;text-transform:uppercase}
.cover h1{position:relative;font-size:34pt;line-height:1.12;margin:7mm 0 5mm;font-weight:800;color:#fff;max-width:150mm}
.cover h1 em{font-style:normal;color:#7dd3fc}
.cover .lead{position:relative;font-size:12.5pt;color:#cbd5e1;max-width:140mm;line-height:1.6}
.cover .shot{position:absolute;inset-inline-start:20mm;bottom:58mm;width:150mm;border-radius:3mm;overflow:hidden;box-shadow:0 8mm 14mm rgba(0,0,0,.45);border:.4mm solid rgba(255,255,255,.2);transform:rotate(-2.5deg)}
html[dir=rtl] .cover .shot{transform:rotate(2.5deg)}
.cover .shot img{display:block;width:100%}
.cover .inside{position:absolute;inset-inline:20mm;bottom:20mm;background:rgba(15,23,42,.55);border:.3mm solid rgba(148,163,184,.35);border-radius:3mm;padding:4mm 5mm;font-size:8.8pt;color:#cbd5e1}
.cover .inside b{color:#7dd3fc;display:block;margin-bottom:1mm;font-size:8pt;letter-spacing:.1em;text-transform:uppercase}
.cover .inside span{white-space:nowrap;margin-inline-end:3.2mm;display:inline-block}

/* chapter pages */
.chapter{break-before:auto}
.banner{break-after:avoid;margin-top:7mm}
.chapter:first-of-type .banner{margin-top:0}
h2.step{font-size:13pt;color:var(--ink);margin:6mm 0 2.5mm;padding-bottom:1.2mm;border-bottom:.5mm solid var(--sky);break-after:avoid;font-weight:800}
h3,.tok{break-after:avoid}
.banner{display:flex;align-items:center;gap:4.5mm;background:var(--band);color:#fff;border-radius:3mm;padding:4mm 5mm;margin-bottom:5mm}
.banner .num{flex:none;width:12mm;height:12mm;border-radius:50%;background:var(--accent);color:#0b1220;font-weight:800;font-size:15pt;display:grid;place-items:center}
.banner h2{margin:0;font-size:17pt;line-height:1.2;color:#fff;font-weight:800}
.banner .kicker{font-size:7.8pt;letter-spacing:.12em;text-transform:uppercase;color:#7dd3fc;font-weight:600}
.banner .lvl{margin-inline-start:auto;flex:none;background:rgba(255,255,255,.14);border-radius:99px;padding:.8mm 3.2mm;font-size:8pt;font-weight:600}
h3{font-size:11.5pt;color:var(--ink);margin:5mm 0 1.5mm;font-weight:800;padding-inline-start:3mm;border-inline-start:1.2mm solid var(--sky)}
p{margin:0 0 2.6mm}
.lead{font-size:10.8pt;color:var(--slate)}
ul,ol.plain{margin:0 0 3mm;padding-inline-start:5.5mm}
li{margin-bottom:1mm}

/* steps */
.steps{list-style:none;margin:2mm 0 3mm;padding:0;counter-reset:s}
.steps li{display:flex;gap:3.5mm;margin:0 0 3mm;break-inside:avoid}
.steps li::before{counter-increment:s;content:counter(s);flex:none;width:6.8mm;height:6.8mm;border-radius:50%;background:var(--accent);color:#0b1220;font-weight:800;font-size:9pt;display:grid;place-items:center;margin-top:.3mm}
.steps b.t{display:block;color:var(--ink)}

/* figure */
figure{margin:3mm 0 4mm;break-inside:avoid}
.frame{border:.3mm solid #cbd5e1;border-radius:2.4mm;overflow:hidden;box-shadow:0 1.4mm 3mm rgba(15,23,42,.14);background:#fff}
.frame .bar{background:#0f172a;height:5mm;display:flex;align-items:center;gap:1.4mm;padding:0 2.4mm}
.frame .bar i{width:1.9mm;height:1.9mm;border-radius:50%;background:#475569;display:block}
.frame .bar i:first-child{background:#38bdf8}
.frame img{display:block;width:100%}
figcaption{font-size:8.4pt;color:var(--muted);margin-top:1.6mm}
figcaption b{color:var(--sky)}
.fig-small{width:78%;margin-inline:auto}
.fig-tiny{width:60%;margin-inline:auto}

/* callouts */
.box{border-radius:2.4mm;padding:3mm 4mm;margin:3mm 0;break-inside:avoid;font-size:9.6pt}
.box .h{display:block;font-weight:800;font-size:9pt;letter-spacing:.06em;text-transform:uppercase;margin-bottom:.8mm}
.tip{background:var(--skyTint);border-inline-start:1.4mm solid var(--sky)}.tip .h{color:#0369a1}
.warn{background:var(--warnTint);border-inline-start:1.4mm solid #f59e0b}.warn .h{color:var(--warn)}
.check{background:var(--goodTint);border-inline-start:1.4mm solid #10b981}.check .h{color:var(--good)}
.note{background:var(--tint);border-inline-start:1.4mm solid var(--slate)}.note .h{color:var(--ink)}
.example{background:var(--band);color:#e2e8f0;border-radius:3mm;padding:4mm 5mm}
.example .h{color:#7dd3fc}.example b{color:#fff}

/* tables */
.tbl{margin:3mm 0;break-inside:avoid}
.tbl .cap{font-size:8pt;letter-spacing:.1em;text-transform:uppercase;font-weight:800;color:var(--sky);margin-bottom:1mm}
table{border-collapse:collapse;width:100%;font-size:9.3pt}
th{background:var(--ink);color:#fff;text-align:start;padding:1.6mm 2.6mm;font-weight:600}
th:first-child{border-start-start-radius:1.8mm}th:last-child{border-start-end-radius:1.8mm}
td{padding:1.5mm 2.6mm;border-bottom:.25mm solid var(--line)}
tr:nth-child(even) td{background:#f8fafc}
td.num,th.num{text-align:end;font-variant-numeric:tabular-nums}

/* contents, glossary, misc */
.toc{list-style:none;padding:0;margin:3mm 0}
.toc li{display:flex;align-items:baseline;gap:2mm;padding:1.2mm 0;border-bottom:.25mm dotted #cbd5e1}
.toc .n{flex:none;width:8mm;color:var(--sky);font-weight:800}
.toc .d{flex:1;color:var(--muted);font-size:8.6pt}
.toc .p{flex:none;font-weight:800;color:var(--ink)}
.toc li b{font-weight:600}
.gloss{display:grid;grid-template-columns:1fr 1fr;gap:2.4mm 5mm}
.gloss div{break-inside:avoid;border:.3mm solid var(--line);border-radius:2mm;padding:2mm 3mm;background:#fff}
.gloss dt{font-weight:800;color:var(--ink)}.gloss dd{margin:0;font-size:9.2pt}
.cl{list-style:none;padding:0;margin:2mm 0}
.cl li{padding-inline-start:7mm;position:relative;margin-bottom:1.6mm}
.cl li::before{content:'';position:absolute;inset-inline-start:0;top:.9mm;width:4mm;height:4mm;border:.5mm solid var(--sky);border-radius:1mm}
.two{display:grid;grid-template-columns:1fr 1fr;gap:4mm}
.pill{display:inline-block;background:var(--skyTint);color:#0369a1;border-radius:99px;padding:0 2.4mm;font-size:8.6pt;font-weight:600}
.dark{page:dark;height:297mm;width:210mm;background:${g.cover};color:#fff;padding:30mm 22mm;break-before:page;break-after:page}
.dark h2{font-size:26pt;color:#fff;margin:0 0 6mm}.dark p,.dark li{color:#cbd5e1;font-size:11.5pt}.dark b{color:#7dd3fc}
`
}

module.exports = { css, loadTheme }
