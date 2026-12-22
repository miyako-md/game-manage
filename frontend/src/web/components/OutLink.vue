<script setup>
import { ExternalLinkIcon } from '@lucide/vue'
defineProps({ href: { type: String, required: true } })
</script>
<template><a :href="href" target="_blank" rel="noopener noreferrer" class="hover:text-foreground focus-visible:ring-ring/50 inline-flex items-baseline gap-1 rounded-sm underline underline-offset-4 outline-none focus-visible:ring-3"><slot /><ExternalLinkIcon class="size-3.5 shrink-0 self-center" aria-hidden="true" /><span class="sr-only">（在新标签页打开）</span></a></template>
