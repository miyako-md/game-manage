<script setup>
import { cn } from 'cn'
import Picture from '@/components/Picture.vue'
/** A small picture beside a written name. Its first letter stands in while there is no picture. `glyph` pictures are white, so they need a dark ground. */
defineOptions({ inheritAttrs: false })
defineProps({ candidates: { type: Array, default: () => [] }, name: { type: String, default: '' }, glyph: Boolean, class: String })
const letter = name => [...String(name || '').replace(/[「」『』《》·：:\s]/g, '')][0] || '?'
</script>
<template><span aria-hidden="true" :class="cn('bg-muted text-muted-foreground inline-flex size-10 shrink-0 items-center justify-center overflow-hidden rounded-md font-medium', glyph && 'bg-foreground/75 text-background dark:bg-muted dark:text-foreground', $props.class)"><Picture :candidates="candidates" class="size-full object-cover object-top">{{ letter(name) }}</Picture></span></template>
