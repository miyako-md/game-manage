<script setup>
import { computed } from 'vue'
import { CarFrontIcon } from '@lucide/vue'
import { cn } from 'cn'
import { nteAssetImage } from '../../../nte-artwork.js'
import Picture from '@/components/Picture.vue'
/** One car, filling whatever box it is given. The official files keep the car in a rounded plate with an empty rim around it, so the picture is enlarged past the rim. */
defineOptions({ inheritAttrs: false })
const props = defineProps({ entry: { type: Object, required: true }, eager: Boolean, class: String })
const picture = computed(() => nteAssetImage('vehicles', props.entry.id))
</script>
<template>
  <span aria-hidden="true" :class="cn('bg-muted text-muted-foreground relative flex items-center justify-center overflow-hidden [container-type:size]', $props.class)">
    <Picture :candidates="[picture]" :eager="eager" class="absolute top-1/2 left-1/2 aspect-[1.9] w-[max(100cqw,190cqh)] max-w-none -translate-x-1/2 -translate-y-[43%] scale-[1.16] object-cover"><slot><CarFrontIcon class="size-10 opacity-40" /></slot></Picture>
  </span>
</template>
