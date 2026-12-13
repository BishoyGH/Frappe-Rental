// Sidebar groups. The screens are rebuilt in a later step, so only the home page is listed for now.
export const sections = [
  {
    items: [{ label: 'Rental', route: 'Home', icon: 'layout-dashboard' }],
  },
]
export const pages = sections.flatMap((s) => s.items)
