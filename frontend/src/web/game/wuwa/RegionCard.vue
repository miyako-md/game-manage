<script setup>
import { computed } from 'vue'
import { ChevronDownIcon } from '@lucide/vue'
import Meter from '@/components/Meter.vue'
import Picture from '@/components/Picture.vue'
import { heroArt } from '@/app/art.js'
import { areaCount } from './exploration.js'
/** One region: its picture with how far it is explored, and under it the areas that are left. The picture takes the height the list leaves free. */
const props = defineProps({ region: { type: Object, required: true }, game: { type: String, required: true } })
const whole = computed(() => Math.trunc(props.region.progress)), rest = computed(() => String(props.region.progress).split('.')[1])
const folds = computed(() => [
  { key: 'fresh', label: `${props.region.untouched ? '看这 ' : ''}${props.region.fresh.length} 个${props.region.untouched ? '区域' : '还没开始'}`, areas: props.region.fresh },
  { key: 'done', label: `${props.region.done.length} 个已完成`, areas: props.region.done },
].filter(fold => fold.areas.length))
</script>
<template>
  <article class="panel @container flex min-w-0 flex-col overflow-hidden" :aria-label="region.name">
    <div class="land on-art relative isolate flex min-h-56 flex-1 flex-col justify-end md:min-h-64">
      <Picture :candidates="[region.picture, heroArt(game)].filter(Boolean)" class="absolute inset-0 -z-10 size-full object-cover" />
      <div class="shade px-4 pt-20 pb-4 md:px-5">
        <div class="flex items-end justify-between gap-3">
          <div class="min-w-0"><h3 class="title text-2xl leading-tight [overflow-wrap:anywhere] md:text-[1.75rem]">{{ region.name }}</h3><p class="mt-1 text-[13.5px] text-white/85">{{ areaCount(region) }}</p></div>
          <p v-if="region.progress == null" class="shrink-0 text-lg text-white/85">探索度未知</p>
          <p v-else-if="region.untouched" class="shrink-0 text-xl font-semibold">还没开始</p>
          <p v-else class="num shrink-0 text-6xl leading-[0.85]">{{ whole }}<span class="text-2xl"><template v-if="rest">.{{ rest }}</template>%</span></p>
        </div>
        <Meter v-if="region.progress != null" class="mt-3.5" :value="region.progress" :max="100" :game="game" :label="region.name + '的探索度'" />
      </div>
    </div>
    <div v-if="region.total" class="px-4 pt-2 pb-2 md:px-5">
      <ul v-if="region.open.length" class="grid gap-x-7 pb-2 @min-[27rem]:grid-cols-2">
        <li v-for="(area, index) in region.open" :key="index" class="pt-2.5 pb-1">
          <p class="mb-1.5 flex items-baseline justify-between gap-3"><span class="[overflow-wrap:anywhere]">{{ area.name }}</span><span v-if="area.progress == null" class="text-muted-foreground shrink-0 text-[13px]">未知</span><b v-else class="num shrink-0 text-lg leading-none">{{ area.progress }}<small class="text-muted-foreground ml-px text-xs">%</small></b></p>
          <Meter class="h-1" :value="area.progress" :max="100" :game="game" :label="area.name + '的探索度'" />
        </li>
      </ul>
      <details v-for="fold in folds" :key="fold.key" class="group/fold border-t first:border-t-0">
        <summary class="text-muted-foreground hover:text-foreground focus-visible:ring-ring/50 flex min-h-11 cursor-pointer list-none items-center justify-between gap-3 rounded-sm outline-none focus-visible:ring-3 [&::-webkit-details-marker]:hidden"><span><span v-if="fold.key === 'done'" class="mr-1.5 inline-block size-2 rounded-full bg-(--line)" aria-hidden="true" />{{ fold.label }}</span><ChevronDownIcon class="size-4 shrink-0 transition-transform group-open/fold:rotate-180" aria-hidden="true" /></summary>
        <ul class="grid gap-x-7 pb-3 @min-[20rem]:grid-cols-2"><li v-for="(area, index) in fold.areas" :key="index" class="py-1 [overflow-wrap:anywhere]">{{ area.name }}</li></ul>
      </details>
    </div>
  </article>
</template>
<style scoped>
.land { background: rgb(var(--shade)); }
.shade { background: linear-gradient(0deg, rgb(var(--shade) / 0.94) 30%, rgb(var(--shade) / 0.66) 66%, transparent); }
</style>
