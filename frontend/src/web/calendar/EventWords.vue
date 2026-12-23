<script setup>
import { StarIcon } from '@lucide/vue'
/** An event's name over what is left of it, each on one line. */
defineProps({ name: String, words: String, mark: { type: Object, default: () => ({}) } })
</script>
<template>
  <span class="min-w-0 leading-[1.35]"><b class="block truncate text-[14.5px] font-bold" :class="mark.done && 'line-through'"><StarIcon v-if="mark.follow" class="mr-1 inline size-3.5 fill-current align-[-2px]" aria-label="已关注" />{{ name || '未命名活动' }}</b><small class="text-foreground/75 block truncate text-[12.5px]">{{ words }}</small></span>
</template>
