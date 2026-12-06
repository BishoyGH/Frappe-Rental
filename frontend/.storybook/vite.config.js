// Storybook builds with its own small config: no dev proxy, no build output folder, no boot-data injection.
import path from 'node:path'
import vue from '@vitejs/plugin-vue'
import frappeui from 'frappe-ui/vite'
import { defineConfig } from 'vite'

export default defineConfig({
  plugins: [frappeui({ lucideIcons: true, frappeProxy: false, jinjaBootData: false, buildConfig: false }), vue()],
  resolve: { alias: { '@': path.resolve(import.meta.dirname, '../src') } },
})
