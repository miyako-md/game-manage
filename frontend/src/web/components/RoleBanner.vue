<script setup>
import Picture from './Picture.vue'
/** The picture at the head of a character's panel. Its lower edge runs into the heading that follows. */
defineProps({ candidates: { type: Array, required: true }, tint: { type: String, default: 'var(--muted)' } })
</script>
<template>
  <div v-if="candidates.some(Boolean)" aria-hidden="true" class="relative -mb-12 h-40 shrink-0 overflow-hidden bg-[radial-gradient(90%_120%_at_60%_20%,color-mix(in_oklab,var(--tint)_70%,#dfeeee),color-mix(in_oklab,var(--tint)_40%,#10171b))] md:-mb-16 md:h-64" :style="{ '--tint': tint }">
    <Picture :candidates="candidates" class="absolute inset-0 size-full object-cover object-[50%_22%]" eager />
    <div class="from-popover absolute inset-0 bg-linear-to-t from-5% to-transparent to-65%" />
  </div>
</template>
