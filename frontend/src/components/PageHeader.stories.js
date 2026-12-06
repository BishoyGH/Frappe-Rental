import PageHeader from './PageHeader.vue'

export default {
  title: 'Shared/PageHeader',
  component: PageHeader,
  decorators: [() => ({ template: '<div class="rounded border"><story /></div>' })],
}

export const Plain = { args: { title: 'Bookings' } }
export const WithIconAndHint = {
  args: { title: 'Cash drawer', icon: '💵', hint: 'Count the cash at the start and end of a shift. A difference is shown so you can explain it.' },
}
export const WithActions = {
  render: (args) => ({
    components: { PageHeader },
    setup: () => ({ args }),
    template: '<PageHeader v-bind="args"><button class="rounded bg-surface-gray-7 px-3 py-1 text-ink-white">New booking</button></PageHeader>',
  }),
  args: { title: 'Bookings', icon: '📅', hint: 'Every booking, newest first. Click one to open it.' },
}
