// The manual (src/content/docs/manual and ar/manual) is written here and is the only copy.
// This script adds the generated screen gallery and checks the manual
// against the staff app: every sidebar entry of frontend/src/nav.js must appear in the English screen reference.
import fs from 'node:fs'
import path from 'node:path'
const root = path.resolve(import.meta.dirname, '../..')
const out = path.resolve(import.meta.dirname, '../src/content/docs')
const pub = path.resolve(import.meta.dirname, '../public')
const BASE = '/Frappe-Rental'
const write = (rel, title, body) => {
  const f = path.join(out, rel)
  fs.mkdirSync(path.dirname(f), { recursive: true })
  fs.writeFileSync(f, `---\ntitle: ${JSON.stringify(title)}\n---\n\n${body}`)
}
// Screen gallery: one PNG per sidebar entry (scripts/docs_shots.mjs) plus the feature screenshots in screens/.
const shots = fs.readdirSync(path.join(root, 'screens')).filter((x) => x.endsWith('.png')).sort()
fs.mkdirSync(path.join(pub, 'screens'), { recursive: true })
for (const s of shots) fs.copyFileSync(path.join(root, 'screens', s), path.join(pub, 'screens', s))
write('screens/gallery.md', 'Screen gallery', 'English screens of the staff app. Regenerate with `scripts/docs_shots.mjs`.\n\n' + shots.map((s) => `### ${s.replace(/\.png$/, '')}\n\n![${s}](${BASE}/screens/${s})\n`).join('\n'))
// Drift check.
const nav = fs.readFileSync(path.join(root, 'frontend/src/nav.js'), 'utf8')
const ref = fs.readFileSync(path.join(out, 'manual/12-screen-reference.md'), 'utf8')
const missing = [...nav.matchAll(/label: '([^']+)', route/g)].map((m) => m[1]).filter((l) => !ref.includes(l))
if (missing.length) { console.error('Screen reference is missing sidebar entries: ' + missing.join(', ')); process.exit(1) }
