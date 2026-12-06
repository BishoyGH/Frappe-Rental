<template>
  <div v-if="!online || queue.length" class="border-b bg-amber-50 px-4 py-2 text-sm text-amber-900" role="status" data-testid="offline-banner">
    <div class="flex flex-wrap items-center gap-3">
      <span>
        <span aria-hidden="true">📡</span>
        <template v-if="!online">{{ __('You are offline. Changes are kept on this device and sent when you are back online.') }}</template>
        <template v-else>{{ __('Some changes are waiting to be sent.') }}</template>
      </span>
      <span v-if="queue.length" class="font-medium" data-testid="offline-count">{{ __('{0} waiting', [queue.length]) }}</span>
      <Button v-if="queue.length" size="sm" :loading="syncing" :label="__('Retry now')" data-testid="offline-retry" @click="flush" />
    </div>
    <ul v-if="queue.length" class="mt-1 space-y-0.5">
      <li v-for="q in queue" :key="q.id" class="flex flex-wrap items-center gap-2" data-testid="offline-item">
        <span>{{ q.label }}</span>
        <span v-if="q.error" class="text-red-700">{{ q.error }}</span>
        <button v-if="q.error" class="underline" @click="discard(q.id)">{{ __('Discard') }}</button>
      </li>
    </ul>
  </div>
</template>

<script setup>
import { Button } from 'frappe-ui'
import { discard, flush, online, queue, syncing } from '../lib/outbox'
import { __ } from '../lib/translate'
</script>
