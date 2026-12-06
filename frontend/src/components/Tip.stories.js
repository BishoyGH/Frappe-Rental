import Tip from './Tip.vue'

export default { title: 'Shared/Tip', component: Tip, argTypes: { text: { control: 'text' } } }

export const Default = {
  render: (args) => ({
    components: { Tip },
    setup: () => ({ args }),
    template: '<p class="pt-8">Security deposit <Tip v-bind="args" /></p>',
  }),
  args: { text: 'Money we hold until the item comes back undamaged. You get it back after the return check.' },
}
