import { FrappeUI, setConfig, frappeRequest } from 'frappe-ui'
import { createApp } from 'vue'
import App from './App.vue'
import { translatePlugin } from './lib/translate'
import { applyAccess } from './lib/access'
import { applyBrand } from './lib/brand'
import { initTheme } from './lib/theme'
import { startSync } from './lib/outbox'
import router from './router'
import './index.css'

// All server calls go through frappe-ui's request helper (CSRF token from the boot data).
setConfig('resourceFetcher', frappeRequest)

initTheme()
applyBrand()
applyAccess()

createApp(App).use(router).use(translatePlugin).use(FrappeUI).mount('#app')

startSync()

// Installable app: the worker is served from /rental/ so it can control the whole app (F157).
if ('serviceWorker' in navigator && location.protocol === 'https:') {
  window.addEventListener('load', () => {
    navigator.serviceWorker.register('/rental/sw.js', { scope: '/rental/' }).catch(() => {})
  })
}
