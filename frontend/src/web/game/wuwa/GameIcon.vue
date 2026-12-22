<script setup>
import { computed } from 'vue'
import { safeWuwaIcon } from '../../../wuwa-icons.js'
import Picture from '@/components/Picture.vue'
/** A small square picture next to a name that is written out; its first character stands in. `src` comes from the source, `candidates` from our own lists. `dark` is for white line art. */
const props = defineProps({ src: String, candidates: Array, name: { type: String, default: '' }, size: { type: String, default: 'md' }, dark: Boolean })
const SIZES = { sm: 'size-6 text-xs', md: 'size-9 text-sm', lg: 'size-14 text-lg' }
const urls = computed(() => props.candidates || [safeWuwaIcon(props.src)].filter(Boolean))
</script>
<template><span class="inline-flex shrink-0 items-center justify-center overflow-hidden rounded-md" :class="[SIZES[size], dark ? 'bg-board text-board-foreground' : 'bg-muted text-muted-foreground']" aria-hidden="true"><Picture :candidates="urls" class="size-full object-cover">{{ name.slice(0, 1) || '·' }}</Picture></span></template>
