<script setup>
import { ChevronDownIcon } from '@lucide/vue'

// In the narrow sheet, keep a whole line for each of the name and main stat.
defineProps({ badge: Object, echo: Boolean })
</script>
<template>
  <summary class="focus-visible:ring-ring/50 grid min-h-11 cursor-pointer list-none grid-cols-[auto_minmax(0,1fr)_auto_auto] items-center gap-x-2 rounded-sm py-1 pr-0.5 outline-none focus-visible:ring-3 sm:flex sm:gap-2.5 sm:py-0 [&::-webkit-details-marker]:hidden">
    <span class="row-span-2 flex shrink-0 justify-center" :class="!echo && 'w-9 sm:w-12'"><slot name="icon" /></span>
    <span class="text-muted-foreground col-start-2 row-start-1 min-w-0 flex-1 py-0.5 leading-tight [overflow-wrap:anywhere] sm:py-1"><slot /></span>
    <b v-if="$slots.main" class="col-start-2 row-start-2 min-w-0 font-bold [overflow-wrap:anywhere] max-sm:text-[13px]"><slot name="main" /></b>
    <span v-if="badge?.value != null" class="col-start-3 row-span-2 row-start-1 shrink-0 text-right whitespace-nowrap sm:min-w-19"><b class="num text-lg">{{ badge.value }}</b><span class="sr-only"> / {{ echo ? 50 : badge.max }} 分</span><b v-if="badge.grade" class="ml-1 text-[13px] text-(--line-text)">{{ badge.grade }}</b></span>
    <ChevronDownIcon class="text-muted-foreground col-start-4 row-span-2 row-start-1 size-4 shrink-0 transition-transform group-open/echo:rotate-180 group-open/piece:rotate-180" aria-hidden="true" />
  </summary>
</template>
