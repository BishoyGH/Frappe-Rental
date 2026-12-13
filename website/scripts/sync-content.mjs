// Generates src/content/docs from the repo's existing Markdown, so the docs have one source.
import fs from 'node:fs';
import path from 'node:path';
const root = path.resolve(import.meta.dirname, '../..');
const out = path.resolve(import.meta.dirname, '../src/content/docs');
const pub = path.resolve(import.meta.dirname, '../public');
const BASE = '/Frappe-Rental';
fs.rmSync(path.join(out, 'course'), { recursive: true, force: true });
for (const d of ['guides', 'videos', 'reference']) fs.rmSync(path.join(out, d), { recursive: true, force: true });

const slug = (s) => s.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');
function write(rel, title, body, order) {
  const f = path.join(out, rel);
  fs.mkdirSync(path.dirname(f), { recursive: true });
  const fm = `---\ntitle: ${JSON.stringify(title)}\n${order ? `sidebar:\n  order: ${order}\n` : ''}---\n\n`;
  fs.writeFileSync(f, fm + body);
}
const strip = (md) => md.replace(/^# .*\n/, '');
const fixLinks = (md) => md.replace(/\]\((?!https?:|#|\/)([^)]*?)\.md(#[^)]*)?\)/g, '](https://github.com/BishoyGH/Frappe-Rental/blob/main/docs/$1.md)');

// Course: split the Level 1 handout (English) by "## N. Title".
const handout = process.env.HANDOUT_DIR || path.join(root, 'website/content/course');
const src = path.join(handout, 'frappe-rental-level1-en.md');
fs.cpSync(path.join(handout, 'figures'), path.join(pub, 'figures'), { recursive: true });
const md = fs.readFileSync(src, 'utf8').replace(/\]\(figures\//g, `](${BASE}/figures/`);
const parts = md.split(/^## (?=\d+\. )/m).slice(1);
for (const p of parts) {
  const [head, ...rest] = p.split('\n');
  const m = head.match(/^(\d+)\. (.*)/);
  write(`course/${String(m[1]).padStart(2, '0')}-${slug(m[2])}.md`, `${m[1]}. ${m[2]}`, rest.join('\n').replace(/^### /gm, '## ').replace(/^#### /gm, '### '), Number(m[1]));
}

// Guides from docs/guide and niche docs.
const guides = { 'admin-setup': 'Admin setup', roles: 'Roles and permissions', accounting: 'Accounting', 'niche-packs': 'Metering, guarding, cleaning', upgrade: 'Upgrading', api: 'API' };
for (const [f, t] of Object.entries(guides)) write(`guides/${f}.md`, t, fixLinks(strip(fs.readFileSync(path.join(root, 'docs/guide', f + '.md'), 'utf8'))));
write('guides/machines.md', 'Printers and copiers', fixLinks(strip(fs.readFileSync(path.join(root, 'docs/MACHINES.md'), 'utf8'))));
write('guides/invoicing.md', 'Invoicing', fixLinks(strip(fs.readFileSync(path.join(root, 'docs/INVOICING.md'), 'utf8'))));
write('guides/contracts.md', 'Contracts', fixLinks(strip(fs.readFileSync(path.join(root, 'docs/CONTRACTS.md'), 'utf8'))));

// Video scripts, with their scene screenshots.
const wt = path.join(root, 'docs/guide/walkthroughs');
if (fs.existsSync(path.join(wt, 'img'))) fs.cpSync(path.join(wt, 'img'), path.join(pub, 'walkthrough-img'), { recursive: true });
for (const f of fs.readdirSync(wt).filter((x) => x.endsWith('.md') && x !== 'README.md')) {
  const b = fs.readFileSync(path.join(wt, f), 'utf8');
  write(`videos/${f}`, b.match(/^# (.*)/)[1], strip(b).replace(/\]\(img\//g, `](${BASE}/walkthrough-img/`).replace(/src="img\//g, `src="${BASE}/walkthrough-img/`));
}

// Reference.
for (const [f, t] of Object.entries({ PLAN: 'Data model and plan', DECISIONS: 'Design decisions', SECURITY: 'Security', COMPATIBILITY: 'Frappe v15 and v16', DEV: 'Developer setup', I18N: 'Languages', ACCESSIBILITY: 'Accessibility' })) {
  write(`reference/${f.toLowerCase()}.md`, t, fixLinks(strip(fs.readFileSync(path.join(root, 'docs', f + '.md'), 'utf8'))));
}
// Screens gallery.
const shots = fs.readdirSync(path.join(root, 'screens')).filter((x) => x.endsWith('.png'));
fs.mkdirSync(path.join(pub, 'screens'), { recursive: true });
for (const s of shots) fs.copyFileSync(path.join(root, 'screens', s), path.join(pub, 'screens', s));
write('reference/screens.md', 'Screen gallery', shots.map((s) => `### ${s.replace(/\.png$/, '')}\n\n![${s}](${BASE}/screens/${s})\n`).join('\n'));
