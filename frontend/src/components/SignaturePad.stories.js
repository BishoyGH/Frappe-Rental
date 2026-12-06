import SignaturePad from './SignaturePad.vue'

export default { title: 'Shared/SignaturePad', component: SignaturePad }

export const Empty = {
  render: () => ({
    components: { SignaturePad },
    data: () => ({ value: '' }),
    template: '<div class="max-w-md"><SignaturePad v-model="value" /><p class="mt-2 text-xs text-ink-gray-5">{{ value ? "PNG captured (" + value.length + " characters)" : "No signature yet" }}</p></div>',
  }),
}
