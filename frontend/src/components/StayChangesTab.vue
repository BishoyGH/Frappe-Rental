<template>
  <div data-testid="changes-tab">
    <p class="mb-3 max-w-2xl text-ink-gray-6">
      <span aria-hidden="true">🔁</span>
      {{ __('Move the guest to another unit, or switch to a different item, in the middle of a stay. The booking, its invoices and its dates stay as they are.') }}
    </p>
    <div v-if="error" class="mb-3 rounded bg-red-50 p-2.5 text-red-700" data-testid="changes-error">{{ error }}</div>
    <div v-if="message" class="mb-3 rounded bg-surface-green-2 p-2.5 text-ink-green-3" data-testid="changes-message">{{ message }}</div>
    <div v-if="canChange" class="grid max-w-4xl gap-4 lg:grid-cols-2">
      <section class="rounded border p-3" data-testid="move-box">
        <h2 class="mb-2 font-semibold"><span aria-hidden="true">🚪</span> {{ __('Move to another unit') }}</h2>
        <FormControl v-model="move.row" type="select" :options="lineOptions" :label="__('Line')" data-testid="move-row" />
        <FormControl v-model="move.to_unit" type="text" class="mt-2" :label="__('New unit')" placeholder="RU-00002" data-testid="move-unit" />
        <FormControl v-model="move.at" type="datetime-local" class="mt-2" :label="__('From')" data-testid="move-at" />
        <FormControl v-model="move.reason" type="text" class="mt-2" :label="__('Reason')" data-testid="move-reason" />
        <Button class="mt-3" variant="solid" :label="__('Move')" :loading="busy === 'move'" :disabled="!move.to_unit || !move.at" data-testid="move-go" @click="doMove" />
      </section>
      <section class="rounded border p-3" data-testid="swap-box">
        <h2 class="mb-2 font-semibold"><span aria-hidden="true">⬆️</span> {{ __('Upgrade or downgrade') }}</h2>
        <FormControl v-model="swap.row" type="select" :options="lineOptions" :label="__('Line')" data-testid="swap-row" />
        <FormControl v-model="swap.new_item" type="text" class="mt-2" :label="__('New item')" placeholder="RI-00002" data-testid="swap-item" />
        <FormControl v-model="swap.at" type="datetime-local" class="mt-2" :label="__('From')" data-testid="swap-at" />
        <FormControl v-model="swap.reason" type="text" class="mt-2" :label="__('Reason')" data-testid="swap-reason" />
        <div class="mt-3 flex items-center gap-2">
          <Button :label="__('Show the difference')" :loading="busy === 'quote'" :disabled="!swap.new_item || !swap.at" data-testid="swap-quote" @click="doQuote" />
          <Button variant="solid" :label="__('Switch')" :loading="busy === 'swap'" :disabled="!quote" data-testid="swap-go" @click="doSwap" />
        </div>
        <p v-if="quote" class="mt-2" data-testid="swap-diff">
          {{ quote.difference > 0 ? __('The guest pays {0} more.', [fmtMoney(quote.difference)]) : quote.difference < 0 ? __('The guest gets {0} in credit.', [fmtMoney(-quote.difference)]) : __('No price difference.') }}
        </p>
      </section>
    </div>
    <h2 class="mb-2 mt-5 font-semibold">{{ __('History') }}</h2>
    <p v-if="!history.length" class="text-ink-gray-5" data-testid="changes-empty">{{ __('No changes during this stay.') }}</p>
    <table v-else class="w-full max-w-4xl text-left text-sm" data-testid="changes-history">
      <thead><tr class="border-b text-ink-gray-5"><th class="py-1.5 pr-3">{{ __('When') }}</th><th class="pr-3">{{ __('Change') }}</th><th class="pr-3">{{ __('From') }}</th><th class="pr-3">{{ __('To') }}</th><th class="pr-3 text-end">{{ __('Difference') }}</th></tr></thead>
      <tbody>
        <tr v-for="h in history" :key="h.name" class="border-b" data-testid="change-row">
          <td class="py-1.5 pr-3">{{ fmtDate(h.effective, true) }}</td>
          <td class="pr-3">{{ h.kind === 'Swap' ? __('Item switched') : __('Unit moved') }}</td>
          <td class="pr-3">{{ h.kind === 'Swap' ? h.from_item : h.from_unit }}</td>
          <td class="pr-3">{{ h.kind === 'Swap' ? h.to_item : h.to_unit }}</td>
          <td class="pr-3 text-end tabular-nums">{{ h.kind === 'Swap' ? fmtMoney(h.amount) : '' }}</td>
        </tr>
      </tbody>
    </table>
  </div>
</template>

<script setup>
import { Button, FormControl } from 'frappe-ui'
import { computed, onMounted, reactive, ref } from 'vue'
import { api } from '../lib/api'
import { fmtDate, fmtMoney } from '../lib/format'
import { __ } from '../lib/translate'

const props = defineProps({ name: { type: String, required: true }, lines: { type: Array, default: () => [] }, canChange: Boolean })
const emit = defineEmits(['changed'])
const history = ref([])
const error = ref('')
const message = ref('')
const busy = ref('')
const quote = ref(null)
const move = reactive({ row: props.lines[0]?.idx || 1, to_unit: '', at: '', reason: '' })
const swap = reactive({ row: props.lines[0]?.idx || 1, new_item: '', at: '', reason: '' })
const lineOptions = computed(() => props.lines.map((l) => ({ label: `${l.idx}. ${l.item_name} · ${l.unit_name || l.rental_unit}`, value: l.idx })))
const errText = (e) => e.messages?.[0] || e.message || __('Something went wrong')
const stamp = (v) => (v || '').replace('T', ' ')

async function load() {
  try {
    history.value = await api('stay_changes.stay_history', { booking: props.name })
  } catch (e) {
    error.value = errText(e)
  }
}
async function run(key, fn) {
  busy.value = key
  error.value = ''
  message.value = ''
  try {
    await fn()
  } catch (e) {
    error.value = errText(e)
  } finally {
    busy.value = ''
  }
}
const doMove = () => run('move', async () => {
  await api('stay_changes.move_unit', { booking: props.name, row: move.row, to_unit: move.to_unit, at: stamp(move.at), reason: move.reason })
  message.value = __('The guest has been moved.')
  move.to_unit = ''
  await load()
  emit('changed')
})
const doQuote = () => run('quote', async () => {
  quote.value = await api('stay_changes.quote_swap', { booking: props.name, row: swap.row, new_item: swap.new_item, at: stamp(swap.at) })
})
const doSwap = () => run('swap', async () => {
  await api('stay_changes.swap_item', { booking: props.name, row: swap.row, new_item: swap.new_item, at: stamp(swap.at), reason: swap.reason })
  message.value = __('The item has been switched.')
  quote.value = null
  swap.new_item = ''
  await load()
  emit('changed')
})
onMounted(load)
</script>
