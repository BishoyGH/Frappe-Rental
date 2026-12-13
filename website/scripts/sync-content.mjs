// The manual (src/content/docs/manual, English) is written here and is the only copy.
// This script checks the manual
// against the staff app: every sidebar entry of frontend/src/nav.js must appear in the English screen reference.
import fs from 'node:fs'
import path from 'node:path'
const root = path.resolve(import.meta.dirname, '../..')
const out = path.resolve(import.meta.dirname, '../src/content/docs')
// Drift check.
const nav = fs.readFileSync(path.join(root, 'frontend/src/nav.js'), 'utf8')
const ref = fs.readFileSync(path.join(out, 'manual/12-screen-reference.md'), 'utf8')
const missing = [...nav.matchAll(/label: '([^']+)', route/g)].map((m) => m[1]).filter((l) => !ref.includes(l))
if (missing.length) { console.error('Screen reference is missing sidebar entries: ' + missing.join(', ')); process.exit(1) }
