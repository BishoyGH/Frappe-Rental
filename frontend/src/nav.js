// Sidebar groups: the 12 screens of the staff app (Order is opened from a list, not from the menu).
export const sections = [
  {
    title: 'Work',
    open: true,
    items: [
      { label: 'Today', route: 'Today', icon: 'layout-dashboard' },
      { label: 'Calendar', route: 'Calendar', icon: 'calendar' },
      { label: 'Availability', route: 'Availability', icon: 'search' },
      { label: 'New booking', route: 'Book', icon: 'calendar-range' },
    ],
  },
  {
    title: 'Orders',
    open: true,
    items: [
      { label: 'Orders', route: 'Orders', icon: 'file-text' },
      { label: 'Handover', route: 'Handover', icon: 'package' },
      { label: 'Visits', route: 'Visits', icon: 'clock' },
      { label: 'Inbox', route: 'Inbox', icon: 'layers' },
    ],
  },
  {
    title: 'Manage',
    open: true,
    items: [
      { label: 'Catalogue', route: 'Catalogue', icon: 'box' },
      { label: 'Reports', route: 'Reports', icon: 'badge-dollar-sign' },
      { label: 'Settings', route: 'Settings', icon: 'settings' },
    ],
  },
]
export const pages = sections.flatMap((s) => s.items)
