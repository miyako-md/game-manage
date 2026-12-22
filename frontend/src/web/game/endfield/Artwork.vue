<script setup>
import { computed } from 'vue'
import { operatorArtwork, operatorImage } from '../../../endfield-reports.js'
import Picture from '@/components/Picture.vue'
/** A picture of an operator or an item from the reviewed hosts; the first character of the name stands in. Size it with a class. */
const props = defineProps({ name: { type: String, default: '' }, src: String, operator: Object, portrait: Boolean })
const candidates = computed(() => props.operator ? [props.portrait && operatorArtwork(props.operator, { portrait: true }), operatorArtwork(props.operator)].filter(Boolean) : [operatorImage(props.src)].filter(Boolean))
</script>
<template><span class="bg-muted text-muted-foreground inline-flex shrink-0 items-center justify-center overflow-hidden rounded-md"><Picture :candidates="candidates" class="size-full" :class="portrait ? 'object-cover object-top' : 'object-contain'"><span aria-hidden="true">{{ [...(name || operator?.name || '？')][0] }}</span></Picture></span></template>
