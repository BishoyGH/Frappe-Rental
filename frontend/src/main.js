import { FrappeUI, setConfig, frappeRequest } from 'frappe-ui'
import { createApp } from 'vue'
import App from './App.vue'
import { translatePlugin } from './lib/translate'
import { applyAccess } from './lib/access'
import { applyBrand } from './lib/brand'
import { initTheme } from './lib/theme'
import router from './router'
import './index.css'

// All server calls go through frappe-ui's request helper (CSRF token from the boot data).
setConfig('resourceFetcher', frappeRequest)

initTheme()
applyBrand()
applyAccess()

createApp(App).use(router).use(translatePlugin).use(FrappeUI).mount('#app')
