import { FrappeUI } from 'frappe-ui'
import { setup } from '@storybook/vue3'
import { translatePlugin } from '../src/lib/translate'
import '../src/index.css'

// Same plugins as the app (main.js), so components render with the real `__()` and frappe-ui styles.
setup((app) => {
  app.use(translatePlugin).use(FrappeUI)
})

export const globalTypes = {
  direction: {
    description: 'Text direction',
    toolbar: { title: 'Direction', items: ['ltr', 'rtl'], dynamicTitle: true },
  },
  contrast: {
    description: 'High-contrast theme (F196)',
    toolbar: { title: 'Contrast', items: ['normal', 'high'], dynamicTitle: true },
  },
}
export const initialGlobals = { direction: 'ltr', contrast: 'normal' }

export const decorators = [
  (story, context) => {
    document.documentElement.dir = context.globals.direction
    document.documentElement.classList.toggle('high-contrast', context.globals.contrast === 'high')
    return { components: { story }, template: '<div class="p-4"><story /></div>' }
  },
]

export const parameters = { controls: { expanded: true }, layout: 'fullscreen' }
