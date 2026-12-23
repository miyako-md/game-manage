<script setup>
import { ChevronDownIcon } from '@lucide/vue'
/** One line of a panel that opens. Its content stays in the page while closed, so typed input is kept and the browser's search finds it. */
defineProps({ title: { type: String, required: true }, note: String })
const open = defineModel('open', { type: Boolean })
</script>
<template>
  <details class="border-t" :open="open" @toggle="open = $event.target.open">
    <summary class="focus-visible:ring-ring/50 hover:bg-foreground/4 -mx-2 flex min-h-12 cursor-pointer list-none items-center gap-x-4 rounded-md px-2 py-1.5 outline-none focus-visible:ring-3 [&::-webkit-details-marker]:hidden"><h3 class="shrink-0 font-semibold">{{ title }}</h3><span class="text-muted-foreground min-w-0 flex-1 truncate text-right text-[13px]">{{ note }}</span><ChevronDownIcon class="text-muted-foreground size-4 shrink-0 transition-transform" :class="open && 'rotate-180'" aria-hidden="true" /></summary>
    <div class="pt-1 pb-5"><slot /></div>
  </details>
</template>
