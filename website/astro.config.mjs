import { defineConfig } from 'astro/config';
import starlight from '@astrojs/starlight';

// Project page: https://bishoygh.github.io/Frappe-Rental/
export default defineConfig({
  site: 'https://bishoygh.github.io',
  base: '/Frappe-Rental',
  integrations: [
    starlight({
      title: 'Frappe Rental',
      description: 'Step-by-step guides for the Frappe Rental app.',
      social: [{ icon: 'github', label: 'GitHub', href: 'https://github.com/BishoyGH/Frappe-Rental' }],
      sidebar: [
        { label: 'Start here', items: [{ slug: 'index' }, { slug: 'install' }] },
        { label: 'Step-by-step course', autogenerate: { directory: 'course' } },
        { label: 'Guides', autogenerate: { directory: 'guides' } },
        { label: 'Video scripts', autogenerate: { directory: 'videos' } },
        { label: 'Reference', autogenerate: { directory: 'reference' } },
      ],
    }),
  ],
});
