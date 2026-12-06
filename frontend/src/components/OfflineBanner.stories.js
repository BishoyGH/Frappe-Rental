import OfflineBanner from './OfflineBanner.vue'
import { queue } from '../lib/outbox'

export default {
  title: 'Shared/OfflineBanner',
  component: OfflineBanner,
  parameters: { docs: { description: { component: 'Shown while the browser is offline or changes wait to be sent. Pick a story to fake a waiting queue.' } } },
}

const withQueue = (items) => () => ({
  components: { OfflineBanner },
  setup() {
    queue.value = items
    return {}
  },
  template: '<OfflineBanner />',
})

export const OneChangeWaiting = { render: withQueue([{ id: 1, label: 'Check out BK-0042' }]) }
export const FailedChange = { render: withQueue([{ id: 1, label: 'Return BK-0043', error: 'The booking was changed by someone else' }, { id: 2, label: 'Check out BK-0044' }]) }
