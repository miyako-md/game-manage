<script setup>
import { computed } from 'vue'
import { CheckIcon } from '@lucide/vue'
import Block from '@/components/Block.vue'
import Meter from '@/components/Meter.vue'
import { readAt } from '@/app/format.js'
import { useGame } from '../use-game.js'
import Part from './Part.vue'
import { show, staminaView } from './model.js'
import { useExpired } from './expired.js'

const { snapshots, capabilities, now } = useGame(), expired = useExpired()
const view = computed(() => staminaView(snapshots.value, { capabilities: capabilities.value, expired: expired.value, now: now.value }))
const done = state => /完|用完/.test(state)
</script>
<template>
  <Block title="体力与日常" :note="view.readAt ? `读取于 ${readAt(view.readAt, now)}` : ''">
    <Part cap="stamina" name="体力数据">
      <div class="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1"><p :class="view.main.state === 'old' && 'text-muted-foreground'"><b class="text-4xl font-semibold">{{ show(view.main.value) }}</b><span class="text-muted-foreground"> / {{ show(view.main.maximum) }} 本性像素</span></p><p :class="view.main.state === 'full' ? 'text-now font-medium' : 'text-muted-foreground'">{{ view.main.text }}</p></div>
      <Meter class="mt-2" game="nte" label="本性像素" :value="view.main.value" :max="view.main.maximum" :class="view.main.state === 'old' && 'opacity-45'" />
      <table class="mt-4 w-full"><caption class="sr-only">日常与周常</caption><tbody>
        <tr v-for="row in view.rows" :key="row.name" class="border-b first:border-t"><th scope="row" class="w-24 py-2.5 text-left font-normal">{{ row.name }}</th><td class="py-2.5"><Meter game="nte" :label="row.name" :value="row.current" :max="row.total" /></td><td class="w-24 py-2.5 pl-4 text-right whitespace-nowrap"><b class="font-semibold">{{ show(row.current) }}</b><span class="text-muted-foreground"> / {{ show(row.total) }}</span></td><td class="w-24 py-2.5 pl-3 text-right text-[13px] max-sm:hidden"><span v-if="done(row.state)" class="text-ok inline-flex items-center gap-1 font-medium"><CheckIcon class="size-4" aria-hidden="true" />{{ row.state }}</span><span v-else class="text-muted-foreground">{{ row.state }}</span></td></tr>
        <tr class="border-b"><th scope="row" class="py-2.5 text-left font-normal">周本剩余</th><td colspan="2" class="py-2.5 text-right"><b class="font-semibold">{{ view.weekly.value }}</b></td><td class="text-muted-foreground py-2.5 pl-3 text-right text-[13px] max-sm:hidden">{{ view.weekly.state }}</td></tr>
      </tbody></table>
      <p class="text-muted-foreground mt-2 text-[13px]">来源可能晚一些才更新，请以游戏内为准。</p>
    </Part>
  </Block>
</template>
