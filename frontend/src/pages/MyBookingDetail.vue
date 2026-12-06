<template>
  <div class="mx-auto max-w-3xl px-4 py-6" data-testid="mb-detail">
    <router-link :to="{ name: 'MyBookings' }" class="text-sm text-ink-blue-3 hover:underline">← {{ __('My bookings') }}</router-link>
    <div v-if="error" class="my-3 rounded bg-red-50 p-2.5 text-red-700" data-testid="mb-error">{{ error }}</div>
    <div v-if="message" class="my-3 rounded bg-green-50 p-2.5 text-green-800" data-testid="mb-message">{{ message }}</div>

    <template v-if="b">
      <div class="my-3 flex flex-wrap items-center gap-3">
        <h1 class="text-xl font-semibold" data-testid="mb-name">{{ b.name }}</h1>
        <StatusBadge :status="b.status" />
        <span class="text-ink-gray-5">{{ fmtDate(b.from_datetime, true) }} → {{ fmtDate(b.to_datetime, true) }}</span>
      </div>

      <div class="rounded border p-3" data-testid="mb-summary">
        <div v-for="l in b.lines" :key="l.rental_item" class="flex justify-between"><span>{{ l.item_name }} × {{ l.qty }}</span><span>{{ money(l.amount) }}</span></div>
        <div v-for="c in b.charges" :key="c.description" class="flex justify-between text-ink-gray-6"><span>{{ c.description }}</span><span>{{ money(c.amount) }}</span></div>
        <div class="flex justify-between text-ink-gray-6"><span>{{ __('Tax') }}</span><span>{{ money(b.total_taxes) }}</span></div>
        <div class="mt-1 flex justify-between font-semibold"><span>{{ __('Total') }}</span><span data-testid="mb-total">{{ money(b.grand_total) }}</span></div>
      </div>

      <section v-if="b.needs_deposit" class="mt-4" data-testid="mb-deposit">
        <p>{{ __('A deposit of {0} is due.', [money(b.deposit_required - b.deposit_paid)]) }}</p>
        <Button class="mt-2" variant="solid" :label="__('Pay deposit')" :loading="busy" data-testid="mb-pay-deposit" @click="pay('Deposit')" />
      </section>

      <section v-if="b.invoices.length" class="mt-4">
        <h2 class="mb-2 font-semibold">{{ __('Invoices') }}</h2>
        <div v-for="i in b.invoices" :key="i.name" class="flex items-center justify-between border-b py-1.5" data-testid="mb-invoice">
          <span>{{ i.name }} · {{ fmtDate(i.posting_date) }}</span>
          <span class="flex items-center gap-3">
            <span>{{ money(i.grand_total) }}</span>
            <Badge v-if="i.paid" :label="__('Paid')" theme="green" />
            <Button v-else size="sm" variant="solid" :label="__('Pay {0}', [money(i.outstanding_amount)])" :loading="busy" :data-testid="`mb-pay-${i.name}`" @click="pay('Balance', i.name)" />
          </span>
        </div>
      </section>

      <section v-if="b.payment_plan" class="mt-4" data-testid="mb-plan">
        <h2 class="mb-2 font-semibold">{{ __('Payment plan') }}</h2>
        <p class="mb-2 text-sm text-ink-gray-6">{{ __('Paid {0} of {1}. Still to pay {2}.', [money(b.payment_plan.paid), money(b.payment_plan.total), money(b.payment_plan.balance)]) }}</p>
        <div v-for="r in b.payment_plan.instalments" :key="r.idx" class="flex items-center justify-between border-b py-1.5" data-testid="mb-plan-row">
          <span>{{ fmtDate(r.due_date) }}</span>
          <span class="flex items-center gap-3">
            <span>{{ money(r.amount) }}</span>
            <Badge :label="__(r.status)" :theme="r.status === 'Paid' ? 'green' : r.status === 'Overdue' ? 'red' : 'gray'" />
          </span>
        </div>
      </section>

      <section v-if="shop && (shop.can_buy || shop.bought.length)" class="mt-4" data-testid="mb-shop">
        <h2 class="mb-2 font-semibold">{{ __('Add-ons') }}</h2>
        <div v-for="e in shop.extras" :key="e.charge" class="flex items-center justify-between border-b py-1.5" data-testid="mb-addon">
          <span>{{ e.label }} <span class="text-sm text-ink-gray-5">{{ e.blurb }}</span></span>
          <Button size="sm" :label="__('Add')" :loading="busy" :data-testid="`mb-addon-add-${e.charge}`" @click="buyAddon(e)" />
        </div>
        <div v-for="x in shop.bought" :key="x.name" class="flex justify-between py-1 text-sm text-ink-gray-6" data-testid="mb-addon-bought">
          <span>{{ x.description }}</span><span>{{ money(x.amount) }} · {{ __(x.status) }}</span>
        </div>
      </section>

      <section v-if="b.hours?.length" class="mt-4" data-testid="mb-hours">
        <h2 class="mb-2 font-semibold">{{ __('Hours worked') }}</h2>
        <div v-for="(h, i) in b.hours" :key="i" class="flex flex-wrap justify-between gap-2 border-b py-1.5" data-testid="mb-hours-row">
          <span>{{ fmtDate(h.event_date) }} · {{ h.provider_name || '-' }}</span>
          <span>{{ h.hours }} {{ __('h') }} × {{ fmtMoney(h.hourly_rate, h.currency || b.currency) }} = <b>{{ fmtMoney(h.amount, h.currency || b.currency) }}</b></span>
        </div>
      </section>

      <section v-if="b.documents.length" class="mt-4">
        <h2 class="mb-2 font-semibold">{{ __('Documents') }}</h2>
        <a v-for="d in b.documents" :key="d.ref" :href="downloadUrl(d)" class="me-4 text-ink-blue-3 hover:underline" data-testid="mb-doc">{{ d.label }}</a>
      </section>

      <section v-if="['Confirmed', 'Checked Out'].includes(b.status) || issues.length" class="mt-4" data-testid="mb-issues">
        <h2 class="mb-2 font-semibold">{{ __('Report a problem') }}</h2>
        <div v-for="i in issues" :key="i.name" class="mb-1 flex justify-between border-b py-1" data-testid="mb-issue">
          <span>{{ i.description }}<span v-if="i.resolution" class="text-sm text-ink-gray-5"> · {{ i.resolution }}</span></span>
          <Badge :label="__(i.status)" :theme="i.status === 'Resolved' ? 'green' : 'orange'" />
        </div>
        <template v-if="['Confirmed', 'Checked Out'].includes(b.status)">
          <FormControl v-model="issueText" type="textarea" :label="__('What is wrong?')" data-testid="mb-issue-text" />
          <div class="mt-2 flex flex-wrap items-center gap-2">
            <input type="file" :aria-label="__('Add a photo')" accept="image/*" capture="environment" data-testid="mb-issue-photo" @change="pickIssuePhoto" />
            <Button variant="solid" :label="__('Send report')" :disabled="issueText.length < 5" :loading="busy" data-testid="mb-issue-send" @click="sendIssue" />
          </div>
        </template>
      </section>

      <section v-if="['Confirmed', 'Checked Out'].includes(b.status)" class="mt-4" data-testid="mb-time-requests">
        <h2 class="mb-2 font-semibold">{{ __('Early check-in or late check-out') }}</h2>
        <TimeRequests :name="name" />
      </section>

      <section v-if="b.status !== 'Cancelled'" class="mt-4" data-testid="mb-messages">
        <h2 class="mb-2 font-semibold">{{ __('Messages') }}</h2>
        <BookingMessages :name="name" />
      </section>

      <section v-if="b.can_review || b.review" class="mt-4" data-testid="mb-review">
        <h2 class="mb-2 font-semibold">{{ __('Your review') }}</h2>
        <div v-if="b.review" data-testid="mb-review-done">
          <span class="text-lg text-amber-500">{{ '★'.repeat(b.review.rating) }}{{ '☆'.repeat(5 - b.review.rating) }}</span>
          <b class="ms-2">{{ b.review.title }}</b>
          <p v-if="b.review.comment" class="whitespace-pre-line">{{ b.review.comment }}</p>
          <p class="text-sm text-ink-gray-5">{{ b.review.status === 'Pending' ? __('Thanks. Your review will show once we have checked it.') : __(b.review.status) }}</p>
          <p v-if="b.review.reply" class="mt-1 rounded bg-surface-gray-1 p-2 text-sm">{{ b.review.reply }}</p>
        </div>
        <div v-else>
          <div class="mb-2 flex gap-1" role="radiogroup" :aria-label="__('Rating')">
            <button v-for="n in 5" :key="n" type="button" class="text-2xl" :class="n <= rating ? 'text-amber-500' : 'text-ink-gray-4'" :aria-label="__('{0} out of 5', [n])" :data-testid="`mb-star-${n}`" @click="rating = n">★</button>
          </div>
          <FormControl v-model="reviewTitle" type="text" :label="__('Title')" class="mb-2" data-testid="mb-review-title" />
          <FormControl v-model="reviewText" type="textarea" :label="__('Comment')" data-testid="mb-review-comment" />
          <Button class="mt-2" variant="solid" :label="__('Send review')" :disabled="!rating" :loading="busy" data-testid="mb-review-send" @click="sendReview" />
        </div>
      </section>

      <section v-if="b.can_change" class="mt-4" data-testid="mb-change">
        <h2 class="mb-2 font-semibold">{{ __('Change dates') }}</h2>
        <div class="flex flex-wrap items-end gap-2">
          <FormControl v-model="from" type="datetime-local" :label="__('From')" data-testid="mb-from" />
          <FormControl v-model="to" type="datetime-local" :label="__('To')" data-testid="mb-to" />
          <Button :label="__('Save')" :loading="busy" data-testid="mb-save" @click="change" />
        </div>
      </section>

      <section v-if="b.can_cancel" class="mt-4">
        <Button v-if="!preview" theme="red" :label="__('Cancel booking')" :loading="busy" data-testid="mb-cancel" @click="showPreview" />
        <div v-else class="rounded border border-red-300 p-3" data-testid="mb-preview">
          <p v-if="preview.held">{{ __('This releases your held dates. Nothing is charged.') }}</p>
          <template v-else>
            <p>{{ __('You get back {0}.', [money(preview.refund)]) }}</p>
            <p v-if="Number(preview.kept)" class="text-ink-gray-6">{{ __('We keep {0} under the cancellation policy.', [money(preview.kept)]) }}</p>
          </template>
          <div class="mt-2 flex gap-2">
            <Button theme="red" variant="solid" :label="__('Yes, cancel')" :loading="busy" data-testid="mb-confirm-cancel" @click="cancel" />
            <Button :label="__('Keep booking')" @click="preview = null" />
          </div>
        </div>
      </section>
    </template>
  </div>
</template>

<script setup>
import { Badge, Button, FormControl } from 'frappe-ui'
import { onMounted, ref } from 'vue'
import { useRoute } from 'vue-router'
import BookingMessages from '../components/BookingMessages.vue'
import StatusBadge from '../components/StatusBadge.vue'
import TimeRequests from '../components/TimeRequests.vue'
import { api } from '../lib/api'
import { fmtDate, fmtMoney } from '../lib/format'
import { __ } from '../lib/translate'

const props = defineProps({ name: { type: String, required: true } })
const route = useRoute()
const b = ref(null)
const busy = ref(false)
const error = ref('')
const message = ref('')
const preview = ref(null)
const shop = ref(null)
const issues = ref([])
const issueText = ref('')
const issuePhoto = ref('')
const from = ref('')
const to = ref('')
const rating = ref(0)
const reviewTitle = ref('')
const reviewText = ref('')

const money = (v) => `${Number(v || 0).toFixed(2)} ${b.value?.currency || ''}`
const toServer = (v) => (v ? String(v).replace('T', ' ') + (String(v).length === 16 ? ':00' : '') : '')
const toInput = (v) => String(v || '').replace(' ', 'T').slice(0, 16)
const errText = (e) => e.messages?.[0] || e.message || __('Something went wrong')
const downloadUrl = (d) => `/api/method/frappe_rental.api.portal.download?name=${encodeURIComponent(props.name)}&kind=${d.kind}&ref=${encodeURIComponent(d.ref)}`

function show(detail) {
  b.value = detail
  from.value = toInput(detail.from_datetime)
  to.value = toInput(detail.to_datetime)
}

async function run(fn, done) {
  busy.value = true
  error.value = ''
  message.value = ''
  try {
    await fn()
    if (done) message.value = done
  } catch (e) {
    error.value = errText(e)
  } finally {
    busy.value = false
  }
}

const load = () =>
  run(async () => {
    show(await api('portal.detail', { name: props.name }))
    shop.value = await api('portal.addons_offered', { name: props.name })
    issues.value = await api('issues.my_issues', { name: props.name })
  })
const pickIssuePhoto = (e) => {
  const file = e.target.files?.[0]
  if (!file) return (issuePhoto.value = '')
  const reader = new FileReader()
  reader.onload = () => (issuePhoto.value = reader.result)
  reader.readAsDataURL(file)
}
const sendIssue = () =>
  run(async () => {
    await api('issues.report_issue', { name: props.name, description: issueText.value, photo: issuePhoto.value || undefined })
    issueText.value = ''
    issuePhoto.value = ''
    issues.value = await api('issues.my_issues', { name: props.name })
  }, __('Thank you. We have been told and will get back to you.'))
const buyAddon = (e) => run(async () => (shop.value = await api('portal.buy_addon', { name: props.name, charge: e.charge, qty: 1 })), __('Added. It will be on your next invoice.'))
const change = () => run(async () => show(await api('portal.change', { name: props.name, from_datetime: toServer(from.value), to_datetime: toServer(to.value) })), __('Dates changed'))
const showPreview = () => run(async () => (preview.value = await api('portal.cancel_preview', { name: props.name })))
const cancel = () =>
  run(async () => {
    show(await api('portal.cancel', { name: props.name }))
    preview.value = null
  }, __('Booking cancelled'))
const sendReview = () =>
  run(async () => {
    await api('review.submit_review', { booking: props.name, rating: rating.value, title: reviewTitle.value || undefined, comment: reviewText.value || undefined })
    await load()
  }, __('Thank you for your review'))
const pay = (purpose, invoice) =>
  run(async () => {
    const out = await api('checkout.pay', { name: props.name, purpose, ...(invoice ? { invoice } : {}) })
    window.location.href = out.payment_url
  })

onMounted(async () => {
  if (route.query.cancelled) error.value = __('Payment was cancelled. You can try again.')
  await load()
  if (route.query.paid && !error.value) message.value = __('Thank you. We will confirm your payment shortly.')
})
</script>
