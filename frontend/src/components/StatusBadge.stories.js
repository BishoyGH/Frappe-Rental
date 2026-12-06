import StatusBadge from './StatusBadge.vue'

export default {
  title: 'Shared/StatusBadge',
  component: StatusBadge,
  argTypes: { status: { control: 'select', options: ['Draft', 'Held', 'Confirmed', 'Active', 'Returned', 'Cancelled', 'Overdue'] } },
}

export const Confirmed = { args: { status: 'Confirmed' } }
export const Held = { args: { status: 'Held' } }
export const Cancelled = { args: { status: 'Cancelled' } }
export const AllStatuses = {
  render: () => ({
    components: { StatusBadge },
    template: `<div class="flex flex-wrap gap-2"><StatusBadge v-for="s in ['Draft','Held','Confirmed','Active','Returned','Cancelled','Overdue']" :key="s" :status="s" /></div>`,
  }),
}
