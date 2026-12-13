import { defineConfig } from 'astro/config';
import starlight from '@astrojs/starlight';

// Project page: https://bishoygh.github.io/Frappe-Rental/
// English is the root language; Arabic (right to left) lives under /ar/. Screenshots are English in both.
export default defineConfig({
  site: 'https://bishoygh.github.io',
  base: '/Frappe-Rental',
  integrations: [
    starlight({
      title: 'Frappe Rental',
      description: 'The Frappe Rental manual: concepts, step-by-step tutorials, billing, and reference.',
      defaultLocale: 'root',
      locales: {
        root: { label: 'English', lang: 'en' },
        ar: { label: 'العربية', lang: 'ar', dir: 'rtl' },
      },
      social: [{ icon: 'github', label: 'GitHub', href: 'https://github.com/BishoyGH/Frappe-Rental' }],
      sidebar: [
        { label: 'Start here', translations: { ar: 'ابدأ من هنا' }, items: [{ slug: 'index' }] },
        { label: 'Manual', translations: { ar: 'الدليل' }, autogenerate: { directory: 'manual' } },
        { label: 'Video scripts', translations: { ar: 'نصوص الفيديو' }, autogenerate: { directory: 'videos' } },
        { label: 'Screens', translations: { ar: 'الشاشات' }, autogenerate: { directory: 'screens' } },
        { label: 'Reference (developers)', translations: { ar: 'مرجع المطورين' }, autogenerate: { directory: 'reference' } },
      ],
    }),
  ],
});
