<script setup>
import { StarIcon } from '@lucide/vue'
import { Button } from '@/components/ui/button'
/** Shows only the starred characters while pressed. On a phone it leads the sliding row, where the end is out of sight. */
const on = defineModel({ type: Boolean })
</script>
<template>
  <Button variant="outline" size="icon" class="size-10.5 max-sm:order-first pointer-coarse:size-11" aria-label="只看收藏" title="只看收藏" :aria-pressed="on" @click="on = !on"><StarIcon :class="on && 'fill-[#eab308] text-[#eab308]'" /></Button>
</template>
