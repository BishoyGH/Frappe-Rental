<template>
  <div ref="root" data-testid="embed-root"><BookFlow /></div>
</template>

<script setup>
import { onBeforeUnmount, onMounted, ref } from 'vue'
import BookFlow from './BookFlow.vue'

// The booking flow as shown inside another website's frame (F079): same page, and it tells the frame how tall it is.
const root = ref(null)
let observer = null
const post = () => window.parent !== window && window.parent.postMessage({ type: 'rental-embed-height', height: document.documentElement.scrollHeight }, '*')
onMounted(() => {
  observer = new ResizeObserver(post)
  observer.observe(root.value)
  post()
})
onBeforeUnmount(() => observer?.disconnect())
</script>
