<script setup>
import { computed } from 'vue'
import { progressView } from '../../../nte-charts.js'
import Block from '@/components/Block.vue'
import Meter from '@/components/Meter.vue'
import { useGame } from '../use-game.js'
import Part from './Part.vue'
import { percent, show } from './model.js'

const { snapshots } = useGame()
const view = computed(() => progressView(snapshots.value.progress?.payload))
// Three tiers of one kind, so three steps of one colour; each step is named beside its count.
const SHADE = { gold: 'bg-(--line)', silver: 'bg-[color-mix(in_oklab,var(--line)_55%,var(--background))]', bronze: 'bg-[color-mix(in_oklab,var(--line)_25%,var(--background))]' }
const known = computed(() => view.value.medals.every(medal => medal.value != null) && view.value.medals.some(medal => medal.value > 0))
</script>
<template>
  <Block title="成就">
    <Part cap="progress" name="成就数据">
      <div class="grid gap-x-10 gap-y-5 sm:grid-cols-2">
        <div><p class="flex items-baseline justify-between"><span><b class="text-3xl font-semibold">{{ show(view.ring.current) }}</b><span class="text-muted-foreground"> / {{ show(view.ring.total) }} 已达成</span></span><span class="text-muted-foreground">{{ percent(view.ring) }}</span></p><Meter class="mt-2" game="nte" label="成就总进度" :value="view.ring.current" :max="view.ring.total" /></div>
        <div><dl class="flex justify-between gap-4"><div v-for="medal in view.medals" :key="medal.key"><dt class="text-muted-foreground flex items-center gap-1.5 text-[13px]"><i class="size-2.5 rounded-[2px]" :class="SHADE[medal.key]" aria-hidden="true" />{{ medal.label }}奖章</dt><dd class="text-xl font-semibold">{{ show(medal.value) }}</dd></div></dl>
          <div v-if="known" class="mt-2 flex h-1.5 gap-[2px]" aria-hidden="true"><i v-for="medal in view.medals.filter(row => row.value)" :key="medal.key" class="rounded-[2px]" :class="SHADE[medal.key]" :style="{ flex: medal.value }" /></div></div>
      </div>
      <table v-if="view.categories.length" class="mt-4 w-full"><caption class="sr-only">各类成就的进度</caption><tbody>
        <tr v-for="row in view.categories" :key="row.key" class="border-b first:border-t"><th scope="row" class="w-2/5 py-2 pr-4 text-left font-normal [overflow-wrap:anywhere] sm:w-48">{{ show(row.name) }}</th><td class="py-2"><Meter game="nte" :label="String(show(row.name))" :value="row.current" :max="row.total" /></td><td class="w-24 py-2 pl-4 text-right whitespace-nowrap"><span class="font-medium">{{ show(row.current) }}</span><span class="text-muted-foreground"> / {{ show(row.total) }}</span></td><td class="text-ok w-20 pl-3 text-right text-[13px] max-sm:hidden">{{ row.over ? '已达目标' : '' }}</td></tr>
      </tbody></table>
    </Part>
  </Block>
</template>
