<template>
  <PageHeader :title="__('Reviews')" />
  <div class="min-w-0 flex-1 overflow-auto px-4 py-3" data-testid="reviews">
    <div v-if="error" class="mb-3 rounded bg-red-50 p-2.5 text-red-700" data-testid="rv-error">{{ error }}</div>
    <p v-if="loaded && !rows.length" class="text-ink-gray-5" data-testid="rv-empty">{{ __('No reviews are waiting for a decision.') }}</p>
    <div v-for="r in rows" :key="r.name" class="mb-3 max-w-2xl rounded border p-3" data-testid="rv-row">
      <div class="flex flex-wrap items-center gap-2">
        <span class="text-lg text-amber-500" :aria-label="__('{0} out of 5', [r.rating])">{{ '★'.repeat(r.rating) }}{{ '☆'.repeat(5 - r.rating) }}</span>
        <b>{{ r.title }}</b>
        <span class="text-ink-gray-5">{{ r.customer }} · {{ r.rental_item }} ·
          <router-link :to="`/bookings/${r.booking}`" class="text-ink-blue-3 hover:underline">{{ r.booking }}</router-link>
        </span>
      </div>
      <p v-if="r.comment" class="mt-2 whitespace-pre-line">{{ r.comment }}</p>
      <FormControl v-model="replies[r.name]" type="text" class="mt-2" :label="__('Public reply (optional)')" :data-testid="`rv-reply-${r.name}`" />
      <div class="mt-2 flex gap-2">
        <Button variant="solid" :label="__('Approve')" data-testid="rv-approve" @click="decide(r, 1)" />
        <Button :label="__('Reject')" data-testid="rv-reject" @click="decide(r, 0)" />
      </div>
    </div>
  </div>
</template>

<script setup>
import { Button, FormControl } from 'frappe-ui'
import { onMounted, reactive, ref } from 'vue'
import PageHeader from '../components/PageHeader.vue'
import { api } from '../lib/api'
import { __ } from '../lib/translate'

const rows = ref([])
const loaded = ref(false)
const error = ref('')
const replies = reactive({})

async function load() {
  try {
    rows.value = await api('review.pending')
  } catch (e) {
    error.value = e.messages?.[0] || e.message || __('Something went wrong')
  }
  loaded.value = true
}
async function decide(r, approve) {
  error.value = ''
  try {
    await api('review.moderate_review', { review: r.name, approve, reply: replies[r.name] || undefined })
  } catch (e) {
    error.value = e.messages?.[0] || e.message || __('Something went wrong')
  }
  await load()
}
onMounted(load)
</script>
