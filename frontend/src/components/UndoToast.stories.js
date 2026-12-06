import UndoToast from './UndoToast.vue'
import { undoable } from '../lib/undo'

export default { title: 'Shared/UndoToast', component: UndoToast }

export const ClickToArchive = {
  render: () => ({
    components: { UndoToast },
    methods: { archive: () => undoable('Booking archived', async () => {}, { seconds: 6 }) },
    template: '<div><button class="rounded border px-3 py-1" @click="archive">Archive booking</button><UndoToast /></div>',
  }),
}
