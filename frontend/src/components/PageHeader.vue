<template>
  <header class="flex min-h-[3.25rem] flex-wrap items-center gap-2 border-b bg-surface-white px-5 py-2">
    <Breadcrumbs :items="crumbs" class="min-w-0" />
    <h1 class="sr-only" data-testid="page-title">{{ title }}</h1>
    <slot name="title-extra" />
    <span class="flex-1" />
    <slot />
  </header>
  <p v-if="hint" class="border-b bg-surface-gray-1 px-5 py-2 text-sm text-ink-gray-6" data-testid="page-hint">
    <span v-if="icon" class="me-1" aria-hidden="true">{{ icon }}</span>{{ hint }}
  </p>
</template>

<script setup>
import { Breadcrumbs } from 'frappe-ui'
import { computed } from 'vue'

const props = defineProps({ title: String, parent: Object, hint: String, icon: String })
const crumbs = computed(() => [
  ...(props.parent ? [props.parent.href ? { label: props.parent.label, onClick: () => (window.location.href = props.parent.href) } : { label: props.parent.label, route: props.parent.to }] : []),
  { label: props.title },
])
</script>
