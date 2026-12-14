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
      { label: 'Orders', href: '/app/rental-order', icon: 'file-text' },
      { label: 'Handover', route: 'Handover', icon: 'package' },
      { label: 'Visits', href: '/app/task?rental_order=%5B%22is%22%2C%22set%22%5D', icon: 'clock' },
      { label: 'Inbox', route: 'Inbox', icon: 'layers' },
    ],
  },
  {
    title: 'Manage',
    open: true,
    items: [
      { label: 'Items', href: '/app/rental-item', icon: 'box' },
      { label: 'Units', href: '/app/rental-unit', icon: 'tag' },
      { label: 'Reports', href: '/app/rental', icon: 'badge-dollar-sign' },
      { label: 'Settings', route: 'Settings', icon: 'settings' },
    ],
  },
]
export const pages = sections.flatMap((s) => s.items)
