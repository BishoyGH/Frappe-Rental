// Arabic handouts keep the app's technical words in English (Bishoy, 2026-12-07), exactly as the screens show them.
// Applied to Arabic text only: Arabic term (with its prefixes and the definite article) -> English term.
const TERMS = [
  ['نوع العنصر', 'Item type'], ['أنواع العناصر', 'Item types'], ['عنصر التأجير', 'Rental item'], ['بطاقات الأسعار', 'Rate cards'], ['بطاقة الأسعار', 'Rate card'], ['بطاقة أسعار', 'Rate card'],
  ['حجز المؤقت', 'Hold'], ['حجز مؤقت', 'Hold'], ['حجزاً مؤقتاً', 'Hold'], ['لوحة المعلومات', 'Dashboard'], ['الشريط الجانبي', 'Sidebar'], ['أمر البيع', 'Sales Order'],
  ['عناصر', 'Items'], ['عنصر', 'Item'], ['وحدات', 'Units'], ['وحدة', 'Unit'], ['عملاء', 'Customers'], ['عميل', 'Customer'], ['حجوزات', 'Bookings'], ['حجز', 'Booking'],
  ['مؤكد', 'Confirmed'], ['مسودة', 'Draft'], ['مُرجَع', 'Returned'], ['فواتير', 'Invoices'], ['فاتورة', 'Invoice'],
  ['تسليم', 'Handover'], ['تأمين', 'Deposit'], ['توفر', 'Availability'], ['تقويم', 'Calendar'], ['حالة', 'Status'], ['موقع', 'Location'], ['نشاط', 'Activity'], ['إجمالي', 'Total'], ['ملخص', 'Summary'],
]
const L = '\\u0621-\\u064A'
const rx = new RegExp(`(?<![${L}])([وفبل]?)(ال|لل)?(${TERMS.map((x) => x[0]).join('|')})(?![${L}])[\\u064B-\\u0652]*`, 'g')
const map = Object.fromEntries(TERMS)
function tech(s) {
  if (typeof s !== 'string' || !/[؀-ۿ]/.test(s)) return s
  return s.replace(rx, (m, pre, art, term, off, str) => {
    // "لل" is ل + the article: keep the preposition; a bare "ل" or "ب" prefix attaches with a tatweel
    let lead = pre
    if (art === 'لل') lead = pre + 'ل'
    if (!art && pre && !/^[وف]$/.test(pre) && m.startsWith(pre + term) === false) lead = pre
    // a lone و/ف before a word that does not take the article is part of the word (e.g. فاتورة): leave those alone
    if (!art && /^[وف]$/.test(pre)) return m
    const sep = lead === 'ل' || lead === 'ب' || lead.endsWith('ل') || lead.endsWith('ب') ? 'ـ' : ''
    return `${lead}${sep}${map[term]}`
  })
}
module.exports = { tech }
