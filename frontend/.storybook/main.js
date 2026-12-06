// Storybook for the shared Vue components (F206). Run `yarn storybook`; `yarn build-storybook` makes a static copy.
export default {
  stories: ['../src/**/*.stories.js'],
  framework: { name: '@storybook/vue3-vite', options: {} },
  core: {
    builder: { name: '@storybook/builder-vite', options: { viteConfigPath: '.storybook/vite.config.js' } },
    disableTelemetry: true,
  },
  addons: [],
  // The prop-table generator chokes on frappe-ui's ListView; the stories do not need it.
  viteFinal(config) {
    const drop = (plugins) =>
      (plugins || []).flatMap((p) => (Array.isArray(p) ? [drop(p)] : p && p.name === 'storybook:vue-docgen-plugin' ? [] : [p]))
    config.plugins = drop(config.plugins)
    return config
  },
}
