<template>
  <div class="mx-auto max-w-xl px-4 py-8" data-testid="vc">
    <h1 class="mb-1 flex items-center gap-2 text-xl font-semibold"><span aria-hidden="true">🔏</span>{{ __('Check a signed contract') }}</h1>
    <p class="mb-4 text-sm text-ink-gray-6">{{ __('This page confirms who signed a contract and when. Drop your PDF to check that it is the exact file that was signed.') }}</p>
    <div v-if="error" class="mb-3 rounded bg-red-50 p-2.5 text-red-700" data-testid="vc-error">{{ error }}</div>
    <div v-if="r && r.valid" class="rounded border p-4" data-testid="vc-valid">
      <p class="mb-2 font-medium text-green-800">{{ __('This is a genuine signed contract.') }}</p>
      <dl class="grid grid-cols-[auto_1fr] gap-x-4 gap-y-1 text-sm">
        <dt class="text-ink-gray-5">{{ __('Contract') }}</dt><dd>{{ r.contract }}</dd>
        <dt class="text-ink-gray-5">{{ __('Signed by') }}</dt><dd data-testid="vc-signer">{{ r.signed_by }}</dd>
        <dt class="text-ink-gray-5">{{ __('Signed on') }}</dt><dd>{{ fmtDate(r.signed_on, true) }}</dd>
        <dt class="text-ink-gray-5">{{ __('Countersigned on') }}</dt><dd>{{ fmtDate(r.countersigned_on, true) }}</dd>
        <dt class="text-ink-gray-5">{{ __('Our stored copy') }}</dt>
        <dd data-testid="vc-intact">{{ r.stored_file_intact ? __('Unchanged since signing') : __('Cannot be confirmed') }}</dd>
      </dl>
      <div class="mt-4 rounded border border-dashed p-3 text-sm" data-testid="vc-drop">
        <label class="block">
          <span class="mb-1 block text-ink-gray-6">{{ __('Check your copy') }}</span>
          <input type="file" accept="application/pdf" data-testid="vc-file" @change="check" />
        </label>
        <p v-if="match !== null" class="mt-2 font-medium" :class="match ? 'text-green-800' : 'text-red-700'" data-testid="vc-match">
          {{ match ? __('Your copy is identical to the signed file.') : __('Your copy is different from the signed file.') }}
        </p>
      </div>
    </div>
    <p v-else-if="r" class="rounded bg-red-50 p-3 text-red-700" data-testid="vc-invalid">{{ __('We could not confirm this contract. Check the address printed on the document.') }}</p>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { api } from '../lib/api'
import { fmtDate } from '../lib/format'
import { __ } from '../lib/translate'

const props = defineProps({ contract: { type: String, required: true }, code: { type: String, required: true } })
const r = ref(null)
const match = ref(null)
const error = ref('')

async function load(fingerprint) {
  try {
    r.value = await api('contract.verify_signed', { contract: props.contract, code: props.code, fingerprint })
    return r.value
  } catch (e) {
    error.value = e.messages?.[0] || e.message || __('Something went wrong')
  }
}
async function check(event) {
  const file = event.target.files?.[0]
  if (!file) return
  const bytes = await file.arrayBuffer()
  const digest = await crypto.subtle.digest('SHA-256', bytes)
  const hex = [...new Uint8Array(digest)].map((b) => b.toString(16).padStart(2, '0')).join('')
  const out = await load(hex)
  match.value = out ? !!out.your_copy_matches : null
}
onMounted(() => load())
</script>
