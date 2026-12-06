<template>
  <UndoToast />
  <LockScreen />
  <OfflineBanner v-if="!route.meta.public" />
  <div v-if="route.meta.public" class="min-h-screen w-full bg-surface-white text-ink-gray-9">
    <router-view />
  </div>
  <div v-else class="flex h-screen w-screen overflow-hidden bg-surface-white text-ink-gray-9">
    <AppSidebar />
    <main class="flex min-w-0 flex-1 flex-col">
      <router-view />
    </main>
    <CommandPalette />
    <ProductTour />
  </div>
</template>

<script setup>
import { defineAsyncComponent, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { startIfNew } from './lib/tour'
import AppSidebar from './components/AppSidebar.vue'
import CommandPalette from './components/CommandPalette.vue'
import UndoToast from './components/UndoToast.vue'

// Loaded on demand so they stay out of the entry chunk (bundle budget, F190).
const LockScreen = defineAsyncComponent(() => import('./components/LockScreen.vue'))
const OfflineBanner = defineAsyncComponent(() => import('./components/OfflineBanner.vue'))
const ProductTour = defineAsyncComponent(() => import('./components/ProductTour.vue'))
const route = useRoute()
onMounted(() => {
  if (!route.meta.public) setTimeout(startIfNew, 800)
})
</script>
