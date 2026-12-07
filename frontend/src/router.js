import { nextTick } from 'vue'
import { createRouter, createWebHistory } from 'vue-router'
import { pages } from './nav'
import Placeholder from './pages/Placeholder.vue'
import { flushPending } from './lib/undo'

const slug = (label) => label.toLowerCase().replace(/\s+/g, '-')
const built = {
  GettingStarted: () => import('./pages/GettingStarted.vue'),
  Bookings: () => import('./pages/BookingsList.vue'),
  Calendar: () => import('./pages/CalendarPage.vue'),
  Availability: () => import('./pages/AvailabilityPage.vue'),
  Handovers: () => import('./pages/HandoversPage.vue'),
  Contracts: () => import('./pages/ContractsList.vue'),
  Dashboard: () => import('./pages/DashboardPage.vue'),
  ReportBuilder: () => import('./pages/ReportBuilderPage.vue'),
  NicheReports: () => import('./pages/NicheReportsPage.vue'),
  NotificationLog: () => import('./pages/NotificationLogPage.vue'),
  BulkPrice: () => import('./pages/BulkPricePage.vue'),
  PriceHistory: () => import('./pages/PriceHistoryPage.vue'),
  PriceSimulator: () => import('./pages/PriceSimulatorPage.vue'),
  Margin: () => import('./pages/MarginPage.vue'),
  ContractProfit: () => import('./pages/ContractProfitPage.vue'),
  ReviewQueue: () => import('./pages/ReviewQueuePage.vue'),
  PriceDemand: () => import('./pages/PriceDemandPage.vue'),
  TodayBoard: () => import('./pages/TodayBoardPage.vue'),
  BillingCalendar: () => import('./pages/BillingCalendarPage.vue'),
  WriteOff: () => import('./pages/WriteOffPage.vue'),
  ActivityFeed: () => import('./pages/ActivityFeedPage.vue'),
  UnitExpiry: () => import('./pages/UnitExpiryPage.vue'),
  ClauseVersions: () => import('./pages/ClauseVersionsPage.vue'),
  AmendmentApprovals: () => import('./pages/AmendmentApprovalsPage.vue'),
  OverdueRisk: () => import('./pages/OverdueRiskPage.vue'),
  ProviderPayouts: () => import('./pages/ProviderPayoutsPage.vue'),
  BulkContracts: () => import('./pages/BulkContractsPage.vue'),
  DeferredRevenue: () => import('./pages/DeferredRevenuePage.vue'),
  Blocks: () => import('./pages/BlocksPage.vue'),
  Issues: () => import('./pages/IssuesPage.vue'),
  MobileToday: () => import('./pages/MobileTodayPage.vue'),
  MyJobs: () => import('./pages/TechnicianPage.vue'),
  Overbooked: () => import('./pages/OverbookedPage.vue'),
  CashDrawer: () => import('./pages/CashDrawerPage.vue'),
  TimeEntry: () => import('./pages/TimeEntryPage.vue'),
  TimeRequests: () => import('./pages/TimeRequestsPage.vue'),
  StaffLoad: () => import('./pages/StaffLoadPage.vue'),
  RateRules: () => import('./pages/RateRulesPage.vue'),
  Meters: () => import('./pages/MetersPage.vue'),
  Guarding: () => import('./pages/GuardingPage.vue'),
  Cleaning: () => import('./pages/CleaningPage.vue'),
  SpareParts: () => import('./pages/SparePartsPage.vue'),
  Machines: () => import('./pages/MachinesPage.vue'),
  Approvals: () => import('./pages/ApprovalsPage.vue'),
  DemandPricing: () => import('./pages/DemandPricingPage.vue'),
  Seasons: () => import('./pages/SeasonsPage.vue'),
  PricingRules: () => import('./pages/PricingRulesPage.vue'),
  Webhooks: () => import('./pages/WebhooksPage.vue'),
  DocumentQueue: () => import('./pages/DocumentQueuePage.vue'),
  Housekeeping: () => import('./pages/HousekeepingPage.vue'),
  System: () => import('./pages/SystemPage.vue'),
  Audit: () => import('./pages/AuditPage.vue'),
  Settings: () => import('./pages/SettingsPage.vue'),
  Quotes: () => import('./pages/QuotesPage.vue'),
  GiftCards: () => import('./pages/GiftCardsPage.vue'),
  Reviews: () => import('./pages/ReviewsPage.vue'),
  Industries: () => import('./pages/IndustriesPage.vue'),
  ImportWizard: () => import('./pages/ImportWizardPage.vue'),
  AccountingExport: () => import('./pages/AccountingExportPage.vue'),
  ScheduledReports: () => import('./pages/ScheduledReportsPage.vue'),
  TemplateEditor: () => import('./pages/TemplateEditorPage.vue'),
  Help: () => import('./pages/HelpPage.vue'),
  ApiAccess: () => import('./pages/ApiAccessPage.vue'),
  Archive: () => import('./pages/ArchivePage.vue'),
  TemplateGallery: () => import('./pages/TemplateGalleryPage.vue'),
  BookingWidget: () => import('./pages/BookingWidgetPage.vue'),
}
const SETUP = ['RateCards', 'ItemTypes', 'Items', 'Units', 'Customers']

const routes = [
  { path: '/', redirect: { name: 'Bookings' } },
  ...pages.map((p) => ({
    path: `/${slug(p.label)}`,
    name: p.route,
    component: SETUP.includes(p.route) ? () => import('./pages/SetupList.vue') : built[p.route] || Placeholder,
    props: SETUP.includes(p.route) ? { screenKey: p.route } : false,
    meta: { title: p.label },
  })),
  ...pages
    .filter((p) => SETUP.includes(p.route))
    .map((p) => ({
      path: `/${slug(p.label)}/:name`,
      name: `${p.route}Form`,
      component: () => import('./pages/SetupForm.vue'),
      props: (r) => ({ screenKey: p.route, name: r.params.name }),
      meta: { title: p.label, section: p.route },
    })),
  {
    path: '/bookings/new',
    name: 'BookingNew',
    component: () => import('./pages/BookingNew.vue'),
    meta: { title: 'New booking', section: 'Bookings' },
  },
  {
    path: '/bookings/:name',
    name: 'BookingDetail',
    component: () => import('./pages/BookingDetail.vue'),
    props: true,
    meta: { title: 'Booking', section: 'Bookings' },
  },
  {
    path: '/book',
    name: 'Book',
    component: () => import('./pages/BookFlow.vue'),
    meta: { title: 'Book', public: true },
  },
  {
    path: '/embed',
    name: 'Embed',
    component: () => import('./pages/EmbedPage.vue'),
    meta: { title: 'Book', public: true },
  },
  {
    path: '/unit-360/:name',
    name: 'Unit360',
    component: () => import('./pages/Unit360Page.vue'),
    props: true,
    meta: { title: 'Unit 360', section: 'Units' },
  },
  {
    path: '/customer/:name',
    name: 'CustomerDetail',
    component: () => import('./pages/CustomerDetail.vue'),
    props: true,
    meta: { title: 'Customer', section: 'Customers' },
  },
  {
    path: '/contracts/:name',
    name: 'ContractDetail',
    component: () => import('./pages/ContractDetail.vue'),
    props: true,
    meta: { title: 'Contract', section: 'Contracts' },
  },
  {
    path: '/my-contracts',
    name: 'MyContracts',
    component: () => import('./pages/MyContracts.vue'),
    meta: { title: 'My contracts', public: true },
  },
  {
    path: '/my-contracts/:name',
    name: 'MyContractDetail',
    component: () => import('./pages/MyContractDetail.vue'),
    props: true,
    meta: { title: 'My contract', public: true },
  },
  {
    path: '/my-bookings',
    name: 'MyBookings',
    component: () => import('./pages/MyBookings.vue'),
    meta: { title: 'My bookings', public: true },
  },
  {
    path: '/my-bookings/:name',
    name: 'MyBookingDetail',
    component: () => import('./pages/MyBookingDetail.vue'),
    props: true,
    meta: { title: 'My booking', public: true },
  },
  {
    path: '/quote/:token',
    name: 'QuoteLink',
    component: () => import('./pages/QuoteLink.vue'),
    props: true,
    meta: { title: 'Your quote', public: true },
  },
  {
    path: '/verify/:contract/:code',
    name: 'VerifyContract',
    component: () => import('./pages/VerifyContract.vue'),
    props: true,
    meta: { title: 'Check a signed contract', public: true },
  },
  {
    path: '/my-account',
    name: 'MyAccount',
    component: () => import('./pages/MyAccount.vue'),
    meta: { title: 'My account', public: true },
  },
  { path: '/:pathMatch(.*)*', redirect: { name: 'Bookings' } },
]

const router = createRouter({ history: createWebHistory('/rental'), routes })
router.beforeEach(async () => {
  await flushPending() // an action still waiting for its Undo runs before the next screen loads (F103)
})
router.afterEach((to, from) => {
  const title = to.params.name || to.meta.title
  document.title = title ? `${title} · Rental` : 'Rental'
  // Move focus to the new page so keyboard and screen reader users start at its top, not in the old menu (F195).
  if (from.name) nextTick(() => document.getElementById('main')?.focus({ preventScroll: true }))
})
export default router
