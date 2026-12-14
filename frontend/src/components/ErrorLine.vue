<template><p v-if="message" class="rounded bg-surface-red-2 px-3 py-2 text-sm text-ink-red-4" role="alert" data-testid="error">{{ message }}</p></template>
<script setup>
defineProps({ message: String })
</script>
