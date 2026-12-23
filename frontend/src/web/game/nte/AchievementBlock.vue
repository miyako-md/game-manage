<script setup>
import { computed } from 'vue'
import { progressView } from '../../../nte-charts.js'
import Block from '@/components/Block.vue'
import Meter from '@/components/Meter.vue'
import Ring from '@/components/Ring.vue'
import { useGame } from '../use-game.js'
import Part from './Part.vue'
import { percent, show } from './model.js'

const { snapshots } = useGame()
const view = computed(() => progressView(snapshots.value.progress?.payload))
// Three tiers of one kind, so three steps of one colour; each step is named beside its count.
const SHADE = { gold: 'bg-(--line)', silver: 'bg-[color-mix(in_oklab,var(--line)_55%,var(--background))]', bronze: 'bg-[color-mix(in_oklab,var(--line)_25%,var(--background))]' }
</script>
<template>
  <Block title="成就">
    <Part cap="progress" name="成就数据">
      <div class="grid items-center gap-x-10 gap-y-5 lg:grid-cols-[auto_minmax(0,1fr)]">
        <div class="flex items-center gap-4 sm:gap-5">
          <Ring :value="view.ring.current" :max="view.ring.total" :size="112" :stroke="8" label="成就总进度"><b class="num text-[2rem] leading-none" aria-hidden="true">{{ percent(view.ring) }}</b></Ring>
          <div class="min-w-0"><p><b class="num text-3xl leading-none">{{ show(view.ring.current) }}</b><span class="text-muted-foreground"> / {{ show(view.ring.total) }} 已达成</span></p>
            <dl class="mt-2.5 flex flex-wrap gap-x-4 gap-y-1.5 sm:gap-x-5"><div v-for="medal in view.medals" :key="medal.key"><dt class="text-muted-foreground flex items-center gap-1.5 text-[13px] whitespace-nowrap"><i class="size-2.5 rounded-[2px]" :class="SHADE[medal.key]" aria-hidden="true" />{{ medal.label }}奖章</dt><dd :class="medal.value == null ? 'text-muted-foreground' : 'num text-xl'">{{ show(medal.value) }}</dd></div></dl></div>
        </div>
        <ul v-if="view.categories.length" aria-label="各类成就的进度" class="grid gap-x-8 gap-y-3.5 sm:grid-cols-2 lg:border-l lg:pl-10 xl:grid-cols-3"><li v-for="row in view.categories" :key="row.key"><p class="mb-1.5 flex items-baseline justify-between gap-3 text-sm"><span class="[overflow-wrap:anywhere]">{{ show(row.name) }}</span><span class="shrink-0"><b class="font-semibold">{{ show(row.current) }}</b><span class="text-muted-foreground"> / {{ show(row.total) }}</span><span v-if="row.over" class="text-ok ml-2 text-[13px]">已达目标</span></span></p><Meter class="h-1" game="nte" :label="String(show(row.name))" :value="row.current" :max="row.total" /></li></ul>
      </div>
    </Part>
  </Block>
</template>
