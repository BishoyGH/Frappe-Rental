// Level 1, Beginner: the general handout for anyone who has never used Frappe Rental (F309). 120+ pages per language.
// The chapters live in parts/l1-*.js; every text is a string or [english, arabic]; screenshots are always the English UI.
const N = 'Nile Rentals'
const { p, h, ul } = require('../lib/dsl')
const chapters = [...require('./parts/l1-a'), ...require('./parts/l1-b'), ...require('./parts/l1-c')]

module.exports = {
  id: 'level1',
  level: ['Level 1', 'المستوى 1'],
  badge: ['Handout · General · Level 1 · Beginner', 'دليل · عام · المستوى 1 · مبتدئ'],
  title: ['Your first day with <em>Frappe Rental</em>', 'يومك الأول مع <em>Frappe Rental</em>'],
  subtitle: [`From your first sign-in to a finished booking, one small step per page. Every example uses the demo company ${N}, so you can follow along.`, `من أول تسجيل دخول حتى حجز مكتمل، خطوة صغيرة في كل صفحة. كل مثال يستخدم الشركة التجريبية «${N}» لتتابع معنا.`],
  footer: ['Frappe Rental · Level 1 · Beginner', 'Frappe Rental · المستوى 1 · مبتدئ'],
  coverFigure: 'bookings-list',
  intro: [],
  chapters,
}
