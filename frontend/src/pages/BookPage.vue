<template>
  <PageHeader :title="__('New booking')" :hint="__('Three steps: what, when, confirm.')" />
  <div class="flex-1 space-y-4 overflow-auto p-4">
    <ol class="flex gap-4 text-sm" data-testid="steps">
      <li v-for="(s, i) in [__('What'), __('Dates'), __('Confirm')]" :key="i" :class="step === i + 1 ? 'font-semibold' : 'text-ink-gray-5'">{{ i + 1 }}. {{ s }}</li>
    </ol>
    <ErrorLine :message="error" />
    <section v-if="step === 1" class="max-w-md space-y-3">
      <label class="block text-sm">{{ __('Customer') }}<LinkPicker v-model="customer" doctype="Customer" data-testid="bk-customer" /></label>
      <label class="block text-sm">{{ __('Type') }}<br />
        <select :aria-label="__('Type')" v-model="type" :class="inputClass" data-testid="bk-type"><option value="">{{ __('Choose') }}</option><option v-for="t in options?.types || []" :key="t">{{ t }}</option></select>
      </label>
      <label class="block text-sm">{{ __('Item') }}<br />
        <select :aria-label="__('Item')" v-model="item" :class="inputClass" data-testid="bk-item"><option value="">{{ __('Choose') }}</option><option v-for="i in items" :key="i.name" :value="i.name">{{ i.item_name }}</option></select>
      </label>
      <Button variant="solid" :disabled="!(customer && type && item)" data-testid="bk-next" @click="step = 2">{{ __('Next') }}</Button>
    </section>
    <section v-else-if="step === 2" class="max-w-md space-y-3">
      <label class="block text-sm">{{ __('From') }}<br /><input v-model="start" type="datetime-local" :class="inputClass" data-testid="bk-start" /></label>
      <label class="block text-sm">{{ __('To') }}<br /><input v-model="end" type="datetime-local" :class="inputClass" data-testid="bk-end" /></label>
      <div class="flex gap-2">
        <Button @click="step = 1">{{ __('Back') }}</Button>
        <Button variant="solid" :loading="checking" data-testid="bk-check" @click="check">{{ __('Check availability') }}</Button>
      </div>
    </section>
    <section v-else class="max-w-md space-y-3">
      <p class="text-sm" data-testid="bk-summary">{{ customer }} · {{ item }} · {{ start }} → {{ end }}<br />
        <span v-if="unit">{{ __('Unit') }}: {{ unit.rental_unit }}</span> <span v-if="unit?.price != null" class="font-medium">{{ unit.price }} {{ unit.currency }}</span></p>
      <div class="flex flex-wrap gap-2">
        <Button @click="step = 2">{{ __('Back') }}</Button>
        <Button data-testid="bk-draft" :loading="saving" @click="book('draft')">{{ __('Save draft') }}</Button>
        <Button data-testid="bk-hold" :loading="saving" @click="book('hold')">{{ __('Hold') }}</Button>
        <Button variant="solid" data-testid="bk-confirm" :loading="saving" @click="book('confirm')">{{ __('Confirm') }}</Button>
      </div>
    </section>
  </div>
</template>
<script setup>
import { Button } from 'frappe-ui'
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import ErrorLine from '../components/ErrorLine.vue'
import LinkPicker from '../components/LinkPicker.vue'
import PageHeader from '../components/PageHeader.vue'
import { api } from '../lib/api'
import { __ } from '../lib/translate'
import { inputClass, localInput, toServer } from '../lib/use'

const router = useRouter()
const step = ref(1)
const customer = ref('')
const type = ref('')
const item = ref('')
const now = new Date()
const start = ref(localInput(new Date(now.getTime() + 24 * 3600e3)))
const end = ref(localInput(new Date(now.getTime() + 48 * 3600e3)))
const options = ref(null)
const unit = ref(null)
const error = ref('')
const checking = ref(false)
const saving = ref(false)
const items = computed(() => (options.value?.items || []).filter((i) => !type.value || i.rental_type === type.value))

async function check() {
  error.value = ''
  checking.value = true
  try {
    const rows = await api('availability', { start: toServer(start.value), end: toServer(end.value), rental_type: type.value, rental_item: item.value })
    if (!rows.length) error.value = __('No unit is free for this period')
    else {
      unit.value = rows[0]
      step.value = 3
    }
  } catch (e) {
    error.value = e?.messages?.join(' ') || e?.message
  } finally {
    checking.value = false
  }
}
async function book(mode) {
  error.value = ''
  saving.value = true
  try {
    const res = await api('book', { customer: customer.value, rental_type: type.value, rental_item: item.value, rental_unit: unit.value?.rental_unit, start: toServer(start.value), end: toServer(end.value), mode })
    router.push({ name: 'Order', params: { name: res.name } })
  } catch (e) {
    error.value = e?.messages?.join(' ') || e?.message
  } finally {
    saving.value = false
  }
}
onMounted(async () => (options.value = await api('booking_options')))
</script>
