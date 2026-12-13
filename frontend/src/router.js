import { nextTick } from 'vue'
import { createRouter, createWebHistory } from 'vue-router'
import { flushPending } from './lib/undo'

const routes = [
  { path: '/', name: 'Home', component: () => import('./pages/HomePage.vue'), meta: { title: 'Rental' } },
  { path: '/:pathMatch(.*)*', redirect: { name: 'Home' } },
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
