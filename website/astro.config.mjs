import { defineConfig } from 'astro/config';
import starlight from '@astrojs/starlight';

// Project page: https://bishoygh.github.io/Frappe-Rental/
export default defineConfig({
  site: 'https://bishoygh.github.io',
  base: '/Frappe-Rental',
  integrations: [
    starlight({
      title: 'Frappe Rental',
      description: 'The Frappe Rental manual: concepts, step-by-step tutorials, billing, and reference.',
      social: [{ icon: 'github', label: 'GitHub', href: 'https://github.com/BishoyGH/Frappe-Rental' }],
      sidebar: [
        { label: 'Start here', items: [{ slug: 'index' }] },
        { label: 'Manual', autogenerate: { directory: 'manual' } },
        { label: 'Video scripts', autogenerate: { directory: 'videos' } },
        { label: 'Screens', autogenerate: { directory: 'screens' } },
      ],
    }),
  ],
});
