<template>
  <PageHeader :title="__('Cash drawer')" />
  <div class="min-w-0 flex-1 overflow-auto px-4 py-3" data-testid="cash-drawer-page">
    <div v-if="error" class="mb-3 rounded bg-red-50 p-2.5 text-red-700" data-testid="cd-error">{{ error }}</div>

    <section v-if="loaded && !session" class="mb-4 max-w-md rounded border p-3" data-testid="cd-open">
      <h2 class="mb-2 font-semibold">{{ __('Open the drawer') }}</h2>
      <FormControl v-model="openingFloat" type="number" :label="__('Opening float')" data-testid="cd-float" />
      <Button class="mt-2" variant="solid" :label="__('Open drawer')" data-testid="cd-open-btn" @click="open" />
    </section>

    <template v-if="session">
      <div class="mb-3 flex items-center gap-4" data-testid="cd-summary">
        <Badge :label="__('Open')" theme="green" />
        <span>{{ __('Expected cash') }}: <b data-testid="cd-expected">{{ session.expected_cash }}</b></span>
        <span class="text-ink-gray-5">{{ session.name }}</span>
      </div>
      <section class="mb-4 max-w-xl rounded border p-3" data-testid="cd-take">
        <h2 class="mb-2 font-semibold">{{ __('Take or move cash') }}</h2>
        <div class="grid gap-2 md:grid-cols-2">
          <FormControl v-model="kind" type="select" :label="__('Type')" :options="kinds" data-testid="cd-kind" />
          <FormControl v-model="amount" type="number" :label="__('Amount')" data-testid="cd-amount" />
          <FormControl v-if="needsBooking" v-model="booking" type="text" :label="__('Booking')" placeholder="RB-00001" data-testid="cd-booking" />
          <FormControl v-model="note" type="text" :label="__('Note')" data-testid="cd-note" />
        </div>
        <Button class="mt-2" variant="solid" :label="__('Record')" data-testid="cd-record" @click="take" />
      </section>

      <table v-if="session.entries.length" class="mb-4 w-full max-w-3xl border-collapse" data-testid="cd-entries">
        <thead><tr><th v-for="h in ['Type', 'Amount', 'Booking', 'Note']" :key="h" :class="th">{{ __(h) }}</th></tr></thead>
        <tbody>
          <tr v-for="(e, i) in session.entries" :key="i" data-testid="cd-entry">
            <td :class="td">{{ __(e.kind) }}</td><td :class="td">{{ e.amount }}</td><td :class="td">{{ e.rental_booking || '-' }}</td><td :class="td">{{ e.note || '-' }}</td>
          </tr>
        </tbody>
      </table>

      <section class="max-w-md rounded border p-3" data-testid="cd-close">
        <h2 class="mb-2 font-semibold">{{ __('Close the drawer') }}</h2>
        <FormControl v-model="counted" type="number" :label="__('Counted cash')" data-testid="cd-counted" />
        <FormControl v-model="closeNote" type="text" class="mt-2" :label="__('Note')" />
        <Button class="mt-2" :label="__('Close drawer')" data-testid="cd-close-btn" @click="close" />
      </section>
    </template>

    <p v-if="closed" class="mt-3 rounded bg-surface-gray-2 p-2.5" data-testid="cd-closed">
      {{ __('Drawer closed. Variance') }}: <b>{{ closed.variance }}</b>
    </p>

    <h2 v-if="history.length" class="mb-2 mt-5 font-semibold">{{ __('Earlier drawers') }}</h2>
    <table v-if="history.length" class="w-full max-w-3xl border-collapse" data-testid="cd-history">
      <thead><tr><th v-for="h in ['Drawer', 'Status', 'Expected', 'Counted', 'Variance']" :key="h" :class="th">{{ __(h) }}</th></tr></thead>
      <tbody>
        <tr v-for="h in history" :key="h.name" data-testid="cd-history-row">
          <td :class="td">{{ h.name }}</td><td :class="td">{{ __(h.status) }}</td><td :class="td">{{ h.expected_cash }}</td><td :class="td">{{ h.counted_cash ?? '-' }}</td><td :class="td">{{ h.variance ?? '-' }}</td>
        </tr>
      </tbody>
    </table>
  </div>
</template>

<script setup>
import { Badge, Button, FormControl } from 'frappe-ui'
import { computed, onMounted, ref } from 'vue'
import PageHeader from '../components/PageHeader.vue'
import { api } from '../lib/api'
import { __ } from '../lib/translate'

const th = 'bg-surface-gray-1 px-2.5 py-1.5 text-start text-sm font-medium text-ink-gray-5'
const td = 'border-b px-2.5 py-2 text-ink-gray-7'
const kinds = ['Invoice payment', 'Deposit', 'Pay in', 'Pay out'].map((v) => ({ label: __(v), value: v }))
const session = ref(null)
const history = ref([])
const loaded = ref(false)
const error = ref('')
const closed = ref(null)
const openingFloat = ref(0)
const kind = ref('Invoice payment')
const amount = ref('')
const booking = ref('')
const note = ref('')
const counted = ref('')
const closeNote = ref('')
const needsBooking = computed(() => ['Invoice payment', 'Deposit'].includes(kind.value))
const errText = (e) => e.messages?.[0] || e.message || __('Something went wrong')

async function load() {
  try {
    const r = await api('cash_drawer.drawer')
    session.value = r.session
    history.value = r.history.filter((h) => h.status === 'Closed')
  } catch (e) {
    error.value = errText(e)
  }
  loaded.value = true
}
async function run(fn) {
  error.value = ''
  try {
    await fn()
  } catch (e) {
    error.value = errText(e)
  }
}
const open = () => run(async () => { closed.value = null; await api('cash_drawer.open_drawer', { opening_float: Number(openingFloat.value || 0) }); await load() })
const take = () => run(async () => {
  session.value = await api('cash_drawer.take_cash', { kind: kind.value, amount: Number(amount.value || 0), booking: needsBooking.value ? booking.value || undefined : undefined, note: note.value || undefined })
  amount.value = ''
  note.value = ''
})
const close = () => run(async () => { closed.value = await api('cash_drawer.close_drawer', { counted: Number(counted.value || 0), note: closeNote.value || undefined }); counted.value = ''; await load() })
onMounted(load)
</script>
