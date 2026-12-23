<script setup>
import { computed, ref, useTemplateRef, watch } from 'vue'
import { useElementSize } from '@vueuse/core'
import { eventPictures, ownPictures } from '@/app/art.js'
import Picture from './Picture.vue'

/**
 * An event's picture, filling its frame. An own picture is often a wide banner: when the frame would cut much of it,
 * it stands over a blurred copy, and a very flat one shows its right part, larger. The title on its left is written
 * under the picture anyway. One so small that it would only be a blur gives way to the stand-in.
 */
const props = defineProps({ event: { type: Object, required: true }, snapshots: { type: Object, default: () => ({}) }, eager: Boolean })
const FLAT = 3.2, COARSE = 1.8
const frame = useTemplateRef('frame'), { width, height } = useElementSize(frame), size = ref(null)
watch(() => [props.event.gameId, props.event.name, props.event.own_images].join(), () => { size.value = null })
const look = computed(() => {
  if (!size.value || !width.value || !height.value) return 'fill'
  const { wide, high } = size.value, ratio = wide / high, room = width.value / height.value, fit = Math.min(ratio / room, room / ratio)
  const kind = fit >= 0.8 ? 'fill' : ratio > FLAT && ratio > room ? 'flat' : 'whole'
  const scale = kind === 'fill' ? Math.max(width.value / wide, height.value / high) : kind === 'flat' ? width.value / FLAT / high : Math.min(width.value / wide, height.value / high)
  return scale > COARSE ? 'coarse' : kind
})
const pictures = computed(() => eventPictures(look.value === 'coarse' ? { ...props.event, own_images: [] } : props.event, props.snapshots))
// The size stays that of the own picture, also while the stand-in is shown for it.
function loaded({ target }) { if (ownPictures(props.event).includes(target.getAttribute('src')) && target.naturalHeight) size.value = { wide: target.naturalWidth, high: target.naturalHeight } }
</script>
<template>
  <span ref="frame" class="absolute inset-0 block overflow-hidden" :data-look="look">
    <Picture v-if="look === 'flat' || look === 'whole'" :candidates="pictures" class="absolute inset-0 size-full scale-125 object-cover object-[70%_50%] blur-lg brightness-75 saturate-125" />
    <Picture :candidates="pictures" :eager="eager" class="absolute inset-x-0 w-full transition-transform duration-500 group-hover/poster:scale-[1.04]" :class="look === 'flat' ? 'top-1/2 aspect-[3.2] -translate-y-1/2 object-cover object-[72%_50%]' : ['inset-y-0 h-full', look === 'whole' ? 'object-contain' : 'object-cover object-[50%_25%]']" @load="loaded" />
  </span>
</template>
