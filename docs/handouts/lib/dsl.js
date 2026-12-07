// Short helpers for writing handout pages. Every text is (english, arabic).
const A = (a, b) => [a, b]
module.exports = {
  pg: (te, ta, ...blocks) => ({ title: A(te, ta), blocks }),
  p: (a, b, lead) => ({ t: 'p', text: A(a, b), lead }),
  h: (a, b) => ({ t: 'h', text: A(a, b) }),
  tip: (a, b) => ({ t: 'tip', text: A(a, b) }),
  warn: (a, b) => ({ t: 'warn', text: A(a, b) }),
  chk: (a, b) => ({ t: 'check', text: A(a, b) }),
  note: (a, b) => ({ t: 'note', text: A(a, b) }),
  ex: (...lines) => ({ t: 'example', lines: lines.map(([a, b]) => A(a, b)) }),
  fig: (id, size) => ({ t: 'fig', id, size }),
  ul: (...items) => ({ t: 'ul', items: items.map(([a, b]) => A(a, b)) }),
  steps: (...items) => ({ t: 'steps', items: items.map(([te, ta, xe, xa]) => ({ title: te ? A(te, ta) : null, text: A(xe, xa) })) }),
  table: (title, head, kinds, ...rows) => ({ t: 'table', title: title && A(...title), head: head.map((x) => (Array.isArray(x) ? A(...x) : x)), kinds, rows: rows.map((r) => r.map((c) => (Array.isArray(c) ? A(...c) : c))) }),
  list: (...items) => ({ t: 'checklist', items: items.map(([a, b]) => A(a, b)) }),
  gloss: (...terms) => ({ t: 'gloss', terms: terms.map(([a, b, c, d]) => [A(a, b), A(c, d)]) }),
}
