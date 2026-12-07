// Sidebar groups, shown as collapsible sections like the standard ERPNext sidebar. A group with no title is always
// visible. `open` groups start expanded; the group holding the current page is always expanded.
export const sections = [
  {
    items: [
      { label: 'Dashboard', route: 'Dashboard', icon: 'layout-dashboard' },
      { label: 'Getting started', route: 'GettingStarted', icon: 'settings-2' },
    ],
  },
  {
    title: 'Rentals',
    open: true,
    items: [
      { label: 'Today board', route: 'TodayBoard', icon: 'layout-dashboard' },
      { label: 'Bookings', route: 'Bookings', icon: 'calendar' },
      { label: 'Calendar', route: 'Calendar', icon: 'calendar-range' },
      { label: 'Availability', route: 'Availability', icon: 'search' },
      { label: 'Quotes', route: 'Quotes', icon: 'file-text' },
      { label: 'Handovers', route: 'Handovers', icon: 'package' },
      { label: 'Overbooked', route: 'Overbooked', icon: 'calendar-range' },
      { label: 'Blocks', route: 'Blocks', icon: 'calendar-range' },
      { label: 'Mobile today', route: 'MobileToday', icon: 'layout-dashboard' },
      { label: 'My jobs', route: 'MyJobs', icon: 'settings-2' },
    ],
  },
  {
    title: 'Contracts',
    items: [
      { label: 'Contracts', route: 'Contracts', icon: 'file-text' },
      { label: 'Bulk contracts', route: 'BulkContracts', icon: 'file-text' },
      { label: 'Amendment approvals', route: 'AmendmentApprovals', icon: 'file-text' },
      { label: 'Clause library', route: 'ClauseVersions', icon: 'file-text' },
      { label: 'Contract profit', route: 'ContractProfit', icon: 'layout-dashboard' },
      { label: 'Review queue', route: 'ReviewQueue', icon: 'file-text' },
      { label: 'Unit expiry', route: 'UnitExpiry', icon: 'calendar-range' },
      { label: 'Document verification', route: 'DocumentQueue', icon: 'file-text' },
    ],
  },
  {
    title: 'Billing and cash',
    items: [
      { label: 'Billing calendar', route: 'BillingCalendar', icon: 'calendar-range' },
      { label: 'Cash drawer', route: 'CashDrawer', icon: 'badge-dollar-sign' },
      { label: 'Write off', route: 'WriteOff', icon: 'badge-dollar-sign' },
      { label: 'Deferred revenue', route: 'DeferredRevenue', icon: 'layout-dashboard' },
      { label: 'Overdue risk', route: 'OverdueRisk', icon: 'layout-dashboard' },
      { label: 'Provider payouts', route: 'ProviderPayouts', icon: 'file-text' },
      { label: 'Gift cards', route: 'GiftCards', icon: 'tag' },
      { label: 'Approvals', route: 'Approvals', icon: 'badge-dollar-sign' },
      { label: 'Accounting export', route: 'AccountingExport', icon: 'file-text' },
    ],
  },
  {
    title: 'Catalog',
    items: [
      { label: 'Items', route: 'Items', icon: 'tag' },
      { label: 'Units', route: 'Units', icon: 'box' },
      { label: 'Customers', route: 'Customers', icon: 'users' },
      { label: 'Reviews', route: 'Reviews', icon: 'users' },
      { label: 'Customer issues', route: 'Issues', icon: 'file-text' },
      { label: 'Spare parts', route: 'SpareParts', icon: 'box' },
      { label: 'Machines', route: 'Machines', icon: 'settings-2' },
      { label: 'Meters', route: 'Meters', icon: 'clock' },
    ],
  },
  {
    title: 'Pricing',
    items: [
      { label: 'Rate cards', route: 'RateCards', icon: 'badge-dollar-sign' },
      { label: 'Rate rules', route: 'RateRules', icon: 'badge-dollar-sign' },
      { label: 'Pricing rules', route: 'PricingRules', icon: 'tag' },
      { label: 'Demand pricing', route: 'DemandPricing', icon: 'tag' },
      { label: 'Seasons', route: 'Seasons', icon: 'calendar-range' },
      { label: 'Bulk price', route: 'BulkPrice', icon: 'badge-dollar-sign' },
      { label: 'Price changes', route: 'PriceHistory', icon: 'badge-dollar-sign' },
      { label: 'Price simulator', route: 'PriceSimulator', icon: 'badge-dollar-sign' },
      { label: 'Price vs demand', route: 'PriceDemand', icon: 'layout-dashboard' },
    ],
  },
  {
    title: 'Staff and services',
    items: [
      { label: 'Time entry', route: 'TimeEntry', icon: 'calendar-range' },
      { label: 'Time requests', route: 'TimeRequests', icon: 'calendar-range' },
      { label: 'Guarding', route: 'Guarding', icon: 'shield' },
      { label: 'Cleaning', route: 'Cleaning', icon: 'sparkles' },
      { label: 'Staff load', route: 'StaffLoad', icon: 'users' },
      { label: 'Housekeeping', route: 'Housekeeping', icon: 'file-text' },
    ],
  },
  {
    title: 'Reports',
    items: [
      { label: 'Business reports', route: 'NicheReports', icon: 'layout-dashboard' },
      { label: 'Report builder', route: 'ReportBuilder', icon: 'file-text' },
      { label: 'Margin per unit', route: 'Margin', icon: 'layout-dashboard' },
      { label: 'Scheduled reports', route: 'ScheduledReports', icon: 'calendar-range' },
      { label: 'Activity feed', route: 'ActivityFeed', icon: 'layout-dashboard' },
      { label: 'Audit trail', route: 'Audit', icon: 'file-text' },
    ],
  },
  {
    title: 'Setup',
    items: [
      { label: 'Item types', route: 'ItemTypes', icon: 'settings-2' },
      { label: 'Template gallery', route: 'TemplateGallery', icon: 'layers' },
      { label: 'Industries', route: 'Industries', icon: 'layers' },
      { label: 'Booking widget', route: 'BookingWidget', icon: 'layout-dashboard' },
      { label: 'Email templates', route: 'TemplateEditor', icon: 'file-text' },
      { label: 'Import data', route: 'ImportWizard', icon: 'layers' },
      { label: 'Webhooks', route: 'Webhooks', icon: 'settings-2' },
      { label: 'API access', route: 'ApiAccess', icon: 'settings-2' },
      { label: 'Notification log', route: 'NotificationLog', icon: 'file-text' },
      { label: 'Archive', route: 'Archive', icon: 'layers' },
      { label: 'System status', route: 'System', icon: 'settings-2' },
    ],
  },
  {
    items: [
      { label: 'Help', route: 'Help', icon: 'settings-2' },
      { label: 'Settings', route: 'Settings', icon: 'settings' },
    ],
  },
]
export const pages = sections.flatMap((s) => s.items)
