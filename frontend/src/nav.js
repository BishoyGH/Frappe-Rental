// Sidebar sections, in the order of the mockups. Pages not built yet show a placeholder.
export const sections = [
  {
    items: [
      { label: 'Dashboard', route: 'Dashboard', icon: 'layout-dashboard' },
      { label: 'Getting started', route: 'GettingStarted', icon: 'settings-2' },
      { label: 'Bookings', route: 'Bookings', icon: 'calendar' },
      { label: 'Calendar', route: 'Calendar', icon: 'calendar-range' },
      { label: 'Availability', route: 'Availability', icon: 'search' },
      { label: 'Contracts', route: 'Contracts', icon: 'file-text' },
      { label: 'Quotes', route: 'Quotes', icon: 'file-text' },
      { label: 'Handovers', route: 'Handovers', icon: 'package' },
      { label: 'Today board', route: 'TodayBoard', icon: 'layout-dashboard' },
      { label: 'Billing calendar', route: 'BillingCalendar', icon: 'calendar-range' },
      { label: 'Write off', route: 'WriteOff', icon: 'badge-dollar-sign' },
    ],
  },
  {
    title: 'Catalog',
    items: [
      { label: 'Gift cards', route: 'GiftCards', icon: 'tag' },
      { label: 'Reviews', route: 'Reviews', icon: 'users' },
      { label: 'Items', route: 'Items', icon: 'tag' },
      { label: 'Units', route: 'Units', icon: 'box' },
      { label: 'Customers', route: 'Customers', icon: 'users' },
    ],
  },
  {
    title: 'Setup',
    items: [
      { label: 'Item types', route: 'ItemTypes', icon: 'settings-2' },
      { label: 'Industries', route: 'Industries', icon: 'layers' },
      { label: 'Rate cards', route: 'RateCards', icon: 'badge-dollar-sign' },
      { label: 'Report builder', route: 'ReportBuilder', icon: 'file-text' },
      { label: 'Notification log', route: 'NotificationLog', icon: 'file-text' },
      { label: 'Bulk price', route: 'BulkPrice', icon: 'badge-dollar-sign' },
      { label: 'Price changes', route: 'PriceHistory', icon: 'badge-dollar-sign' },
      { label: 'Price simulator', route: 'PriceSimulator', icon: 'badge-dollar-sign' },
      { label: 'Margin per unit', route: 'Margin', icon: 'layout-dashboard' },
      { label: 'Price vs demand', route: 'PriceDemand', icon: 'layout-dashboard' },
      { label: 'Activity feed', route: 'ActivityFeed', icon: 'layout-dashboard' },
      { label: 'Unit expiry', route: 'UnitExpiry', icon: 'calendar-range' },
      { label: 'Customer issues', route: 'Issues', icon: 'file-text' },
      { label: 'Document verification', route: 'DocumentQueue', icon: 'file-text' },
      { label: 'Housekeeping', route: 'Housekeeping', icon: 'file-text' },
      { label: 'System status', route: 'System', icon: 'settings-2' },
      { label: 'Audit trail', route: 'Audit', icon: 'file-text' },
      { label: 'Settings', route: 'Settings', icon: 'settings' },
    ],
  },
]
export const pages = sections.flatMap((s) => s.items)
