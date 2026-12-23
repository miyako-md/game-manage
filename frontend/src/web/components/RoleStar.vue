<script setup>
import { nextTick, ref } from 'vue'
import { StarIcon } from '@lucide/vue'
import { Button } from '@/components/ui/button'
/** The star of one character: in the corner of its card, or with `wide` as a button with words at the foot of its panel. */
defineProps({ name: { type: String, default: '' }, on: Boolean, disabled: Boolean, title: String, wide: Boolean })
const emit = defineEmits(['toggle']), star = ref(null)
async function press() {
  emit('toggle')
  await nextTick()
  // The card moved to its new place in the list, and moving it takes the focus away.
  if (star.value?.isConnected && document.activeElement === document.body) star.value.focus({ preventScroll: true })
}
</script>
<template>
  <Button v-if="wide" variant="secondary" class="border-border aria-pressed:border-[#eab308]/45 aria-pressed:bg-[#eab308]/12 pointer-coarse:h-11" :aria-pressed="on" :disabled="disabled" :title="title" @click="$emit('toggle')"><StarIcon data-icon="inline-start" :class="on && 'fill-[#eab308] text-[#eab308]'" />{{ on ? '已收藏' : '收藏' }}</Button>
  <button v-else ref="star" type="button" class="focus-visible:ring-ring/60 grid size-10 place-items-center rounded-full border border-white/15 bg-black/45 backdrop-blur-sm transition outline-none hover:bg-black/70 focus-visible:ring-3 disabled:opacity-40 pointer-coarse:size-11" :class="on && 'text-[#ffd43b]'" :aria-label="`${on ? '取消收藏' : '收藏'} ${name}`" :aria-pressed="on" :disabled="disabled" :title="title" @click="press"><StarIcon class="size-[1.125rem]" :class="on && 'fill-current'" /></button>
</template>
