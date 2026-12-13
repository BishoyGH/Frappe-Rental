<template>
  <a href="#main" class="sr-only z-[100] rounded bg-surface-white px-3 py-2 text-ink-gray-9 shadow focus:not-sr-only focus:fixed focus:start-2 focus:top-2" data-testid="skip-link" @click.prevent="skipToMain">{{ __('Skip to content') }}</a>
  <UndoToast />
  <div class="flex h-screen w-screen overflow-hidden bg-surface-white text-ink-gray-9">
    <AppSidebar />
    <main id="main" tabindex="-1" class="flex min-w-0 flex-1 flex-col outline-none">
      <router-view />
    </main>
  </div>
</template>

<script setup>
import AppSidebar from './components/AppSidebar.vue'
import UndoToast from './components/UndoToast.vue'

const skipToMain = () => document.getElementById('main')?.focus()
</script>
