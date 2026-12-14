import { nextTick } from 'vue'
import { createRouter, createWebHistory } from 'vue-router'
import { flushPending } from './lib/undo'

const page = (path, name, file, title, extra = {}) => ({ path, name, component: () => import(`./pages/${file}.vue`), meta: { title, ...extra } })
const routes = [
  page('/', 'Today', 'TodayPage', 'Today'),
  page('/calendar', 'Calendar', 'CalendarPage', 'Calendar'),
  page('/availability', 'Availability', 'AvailabilityPage', 'Availability'),
  page('/book', 'Book', 'BookPage', 'New booking'),
  page('/orders', 'Orders', 'OrdersPage', 'Orders'),
  { path: '/orders/:name', name: 'Order', component: () => import('./pages/OrderPage.vue'), props: true, meta: { title: 'Order', section: 'Orders' } },
  page('/handover', 'Handover', 'HandoverPage', 'Handover'),
  page('/visits', 'Visits', 'VisitsPage', 'Visits'),
  page('/inbox', 'Inbox', 'InboxPage', 'Inbox'),
  page('/catalogue', 'Catalogue', 'CataloguePage', 'Catalogue'),
  page('/reports', 'Reports', 'ReportsPage', 'Reports'),
  page('/settings', 'Settings', 'SettingsPage', 'Settings'),
  { path: '/:pathMatch(.*)*', redirect: { name: 'Today' } },
]

const router = createRouter({ history: createWebHistory('/rental'), routes })
router.beforeEach(async () => {
  await flushPending() // an action still waiting for its Undo runs before the next screen loads
})
router.afterEach((to, from) => {
  document.title = to.meta.title ? `${to.meta.title} · Rental` : 'Rental'
  // Move focus to the new page so keyboard and screen reader users start at its top, not in the old menu.
  if (from.name) nextTick(() => document.getElementById('main')?.focus({ preventScroll: true }))
})
export default router
