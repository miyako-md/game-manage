<script setup>
import { ChevronDownIcon } from '@lucide/vue'

// Keep native mobile pickers, including for long lists of named limited pools.
defineProps({ label: { type: String, required: true }, disabled: Boolean, hero: Boolean })
const value = defineModel()
</script>
<template>
  <span class="relative block min-w-0">
    <select v-model="value" :aria-label="label" :disabled="disabled"
      class="rounded-btn focus-visible:ring-ring/50 h-10 w-full min-w-0 cursor-pointer appearance-none truncate border py-1 pr-9 pl-3 text-base font-medium outline-none focus-visible:ring-3 disabled:opacity-60 max-md:h-11 md:text-sm"
      :class="hero ? 'border-white/30 bg-black/40 text-white backdrop-blur [color-scheme:dark]' : 'border-input bg-card text-foreground'">
      <slot />
    </select>
    <ChevronDownIcon class="pointer-events-none absolute top-1/2 right-3 size-4 -translate-y-1/2 opacity-70" aria-hidden="true" />
  </span>
</template>
