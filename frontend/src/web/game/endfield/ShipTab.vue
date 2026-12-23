<script setup>
import { ref } from 'vue'
import { SHIP_CONVERSION_MODEL, shipPercent } from '../../../endfield-ship.js'
import { Button } from '@/components/ui/button'
import Block from '@/components/Block.vue'
import Meter from '@/components/Meter.vue'
import OutLink from '@/components/OutLink.vue'
import Artwork from './Artwork.vue'
import Figures from './Figures.vue'
import ProfileGate from './ProfileGate.vue'
import { rows, shown } from './profile.js'
import { LOW_MOOD, isTired, staffNote } from './ship.js'

const raw = ref(false)
const facts = ship => [['房间', ship?.summary?.room_count], ['有人进驻的房间', ship?.summary?.staffed_rooms], ['进驻的干员', ship?.summary?.operator_slots]]
const residentName = operator => String(operator.name || operator.id || operator.charId || '未知干员')
const moodNote = (operator, outdated) => operator.mood_percent == null ? operator.mood_raw > 10000 ? '超出换算范围' : '心情未知' : isTired(operator) ? outdated ? '读取时心情偏低' : '该休息了' : ''
</script>
<template>
  <ProfileGate v-slot="{ report, outdated }" shows="各舱室驻守干员的心情与信赖">
    <Block plain title="帝江号" note="心情百分比由接口数值换算，不是官方直接给出的数字">
      <p v-if="!rows(report.ship?.rooms).length" class="panel text-muted-foreground px-4 py-5">还没有帝江号资料。</p>
      <div class="grid items-stretch gap-3 md:gap-4 xl:grid-cols-2 3xl:grid-cols-3">
        <section v-for="(room, index) in rows(report.ship?.rooms)" :key="room.id || index" class="panel flex flex-col px-4 pt-4 pb-4 md:px-5 md:pb-5" :class="!rows(room.operators).length && 'self-start'" :aria-label="room.name || '未命名舱室'">
          <header class="mb-4 flex items-start justify-between gap-3 border-b pb-3.5">
            <div class="min-w-0"><h3 class="title text-lg leading-snug [overflow-wrap:anywhere] md:text-xl">{{ room.name || '未命名舱室' }}</h3><p class="text-muted-foreground mt-0.5 text-[13px]">{{ staffNote(room) }}</p></div>
            <p v-if="room.level != null" class="shrink-0 border border-(--line)/40 bg-(--line)/15 px-2.5 py-1 text-(--line-text)"><b class="num text-[1.75rem] leading-none">{{ room.level }}</b><span class="ml-0.5 text-[13px]">级</span></p>
            <p v-else class="text-muted-foreground shrink-0 border px-2.5 py-1.5 text-[13px]">等级未知</p>
          </header>
          <p v-if="!rows(room.operators).length" class="text-muted-foreground border-input bg-foreground/[0.025] grid min-h-24 flex-1 place-items-center border-[1.5px] border-dashed px-4 text-center">{{ room.operators_available === true ? '没有安排干员' : '来源没有提供驻守干员' }}</p>
          <ul v-else class="grid gap-2.5 sm:grid-cols-2 sm:gap-3">
            <li v-for="(operator, number) in rows(room.operators)" :key="operator.id || operator.charId || number" class="on-art grid grid-cols-[5.125rem_minmax(0,1fr)] overflow-hidden border bg-[rgb(var(--shade))]" :class="[isTired(operator) && 'border-now/60', outdated && 'opacity-75']">
              <span class="relative block min-h-24 overflow-hidden bg-[radial-gradient(100%_70%_at_50%_20%,rgb(255_255_255/0.13),rgb(255_255_255/0.02))]"><Artwork :operator="{ ...operator, id: String(operator.id ?? operator.charId ?? ''), name: residentName(operator) }" portrait class="absolute inset-0 size-full rounded-none bg-transparent text-2xl" /></span>
              <div class="grid grid-cols-[minmax(0,1fr)_auto] content-center items-baseline gap-x-2 gap-y-1.5 px-3 py-2.5 md:px-3.5">
                <p class="text-[15px] leading-snug font-semibold [overflow-wrap:anywhere]">{{ residentName(operator) }}</p>
                <p><span class="sr-only">心情</span><b class="num text-2xl leading-none" :class="isTired(operator) ? 'text-now' : operator.mood_percent == null && 'text-white/70'">{{ operator.mood_percent == null ? '—' : shipPercent(operator.mood_percent) }}</b></p>
                <Meter class="col-span-2 rounded-none" :class="isTired(operator) && '[&>span]:!bg-(--now)'" :value="operator.mood_percent" :max="100" :label="`${residentName(operator)}的心情`" />
                <p v-if="moodNote(operator, outdated)" class="col-span-2 text-[13px]" :class="isTired(operator) ? 'text-now font-semibold' : 'text-white/75'">{{ moodNote(operator, outdated) }}</p>
                <p class="col-span-2 text-[13px] text-white/75">信赖 {{ operator.trust_percent == null ? '未知' : [operator.trust_level_name, shipPercent(operator.trust_percent)].filter(Boolean).join(' ') }}</p>
                <p v-if="raw" class="col-span-2 text-xs text-white/75">原始数值 心情 {{ shown(operator.mood_raw) }}，信赖 {{ shown(operator.trust_raw) }}</p>
              </div>
            </li>
          </ul>
        </section>
      </div>
      <details class="panel mt-4 px-4 md:px-5">
        <summary class="focus-visible:ring-ring/50 cursor-pointer rounded-sm py-3 font-medium outline-none focus-visible:ring-3">百分比怎么算，查看原始数值</summary>
        <div class="flex flex-col items-start gap-3 pt-1 pb-4">
          <Figures :rows="facts(report.ship)" />
          <p class="max-w-prose">心情和信赖按一份公开的非官方模型（原站接口 v3.5.0）换算，只对应读取时的数值，不推算现在的状态。</p>
          <p class="max-w-prose">心情的原始数值是 0 至 10000，对应 0 至 100%，超出范围时只保留原始数值。低于 {{ LOW_MOOD }}% 时标红，这是本站的提醒线，不是游戏里的规则。</p>
          <p class="max-w-prose">信赖最高 200%，按阈值分为友好、亲近和信任。</p>
          <p class="flex flex-wrap items-center gap-x-4 gap-y-2"><Button size="sm" variant="outline" :aria-pressed="raw" @click="raw = !raw">{{ raw ? '隐藏原始数值' : '显示原始数值' }}</Button><OutLink :href="SHIP_CONVERSION_MODEL.source_url">查看公开的模型说明</OutLink></p>
        </div>
      </details>
    </Block>
  </ProfileGate>
</template>
