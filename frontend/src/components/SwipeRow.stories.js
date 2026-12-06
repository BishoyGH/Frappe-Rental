import SwipeRow from './SwipeRow.vue'

export default {
  title: 'Shared/SwipeRow',
  component: SwipeRow,
  parameters: { docs: { description: { component: 'Drag a row 80 px or more to the right or left to trigger an action. A short drag springs back.' } } },
}

export const CheckOutOrSkip = {
  render: (args) => ({
    components: { SwipeRow },
    setup: () => ({ args }),
    template: '<div class="max-w-sm"><SwipeRow v-bind="args"><p class="font-medium">BK-0042 · Camera kit</p><p class="text-sm text-ink-gray-5">Due today 10:00</p></SwipeRow></div>',
  }),
  args: { rightLabel: 'Check out', leftLabel: 'Skip', onRight: () => {}, onLeft: () => {} },
}
