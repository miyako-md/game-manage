<script setup>
import { ref } from 'vue'
import { SHIP_CONVERSION_MODEL, shipPercent, trustStage } from '../../../endfield-ship.js'
import { Button } from '@/components/ui/button'
import Block from '@/components/Block.vue'
import Meter from '@/components/Meter.vue'
import OutLink from '@/components/OutLink.vue'
import Artwork from './Artwork.vue'
import Figures from './Figures.vue'
import ProfileGate from './ProfileGate.vue'
import { rows, shown } from './profile.js'

const raw = ref(false)
const facts = ship => [['房间数', ship?.summary?.room_count], ['有驻守记录的房间', ship?.summary?.staffed_rooms], ['驻守席位记录', ship?.summary?.operator_slots]]
const residentName = operator => String(operator.name || operator.id || operator.charId || '未知干员')
const stageOf = operator => trustStage(operator.trust_percent, operator.trust_level_name)
const moodNote = operator => operator.mood_percent != null ? '' : operator.mood_raw > 10000 ? '超出换算范围' : '观测值未知'
</script>
<template>
  <ProfileGate v-slot="{ report, outdated }" shows="各舱室驻守干员的心情与信赖">
    <Block title="帝江号" note="按读取时的数值换算">
      <template #actions><Button size="sm" variant="outline" :aria-pressed="raw" @click="raw = !raw">{{ raw ? '隐藏原始数值' : '显示原始数值' }}</Button></template>
      <Figures :rows="facts(report.ship)" class="border-b pb-3" />
      <p v-if="!rows(report.ship?.rooms).length" class="text-muted-foreground py-4">还没有帝江号资料。</p>
      <div class="grid gap-3 pt-5 md:gap-4 lg:grid-cols-2">
        <section v-for="(room, index) in rows(report.ship?.rooms)" :key="room.id || index" class="bg-background border px-4 py-3"><h3 class="flex justify-between gap-3 border-b pb-1.5 font-semibold"><span class="[overflow-wrap:anywhere]">{{ room.name || '未命名舱室' }}</span><span class="shrink-0 text-(--line-text)">等级 {{ shown(room.level) }}</span></h3>
          <p v-if="!rows(room.operators).length" class="text-muted-foreground border-b py-2.5">{{ room.operators_available === true ? '没有干员驻守。' : '来源没有提供驻守干员。' }}</p>
          <ul v-else><li v-for="(operator, number) in rows(room.operators)" :key="operator.id || operator.charId || number" class="grid grid-cols-[4rem_minmax(0,1fr)_minmax(0,1fr)] items-center gap-x-4 gap-y-1.5 border-b py-2.5 last:border-b-0 sm:grid-cols-[4rem_minmax(0,1fr)_minmax(0,1fr)_minmax(0,1fr)]">
            <Artwork :operator="{ ...operator, id: String(operator.id ?? operator.charId ?? ''), name: residentName(operator) }" portrait class="h-20 w-16 max-sm:row-span-2" /><p class="font-medium [overflow-wrap:anywhere] max-sm:col-span-2">{{ residentName(operator) }}</p>
            <div class="self-start"><p class="flex justify-between gap-2 text-[13px]"><span class="text-muted-foreground">心情</span>{{ shipPercent(operator.mood_percent) }}</p><Meter class="mt-1" :value="operator.mood_percent" :max="100" game="endfield" :label="`${residentName(operator)}的心情`" :class="outdated && 'opacity-45'" /><p v-if="moodNote(operator)" class="text-muted-foreground mt-0.5 text-xs">{{ moodNote(operator) }}</p><p v-if="raw" class="text-muted-foreground mt-0.5 text-xs">原始 {{ shown(operator.mood_raw) }}</p></div>
            <div class="self-start"><p class="flex justify-between gap-2 text-[13px]"><span class="text-muted-foreground">信赖 {{ operator.trust_level_name || '阶段未知' }}</span>{{ shipPercent(operator.trust_percent) }}</p><Meter class="mt-1" :value="stageOf(operator)?.value" :max="100" game="endfield" :label="`${residentName(operator)}的信赖，${stageOf(operator)?.level || ''}阶段内的进度`" :class="outdated && 'opacity-45'" /><p v-if="raw" class="text-muted-foreground mt-0.5 text-xs">原始 {{ shown(operator.trust_raw) }}</p></div>
          </li></ul>
        </section>
      </div>
      <details class="mt-5 max-w-prose"><summary class="cursor-pointer font-medium">百分比怎么算</summary><p class="mt-1.5">心情和信赖按一份公开的非官方模型（原站接口 v3.5.0）换算，只对应读取时的数值，不推算现在的状态。</p><p class="mt-1.5">心情的原始数值是 0 至 10000，对应 0 至 100%，超出范围时只保留原始数值。信赖最高 200%，按阈值分为友好、亲近和信任，进度条只表示当前阶段内的进度。</p><p class="mt-1.5"><OutLink :href="SHIP_CONVERSION_MODEL.source_url">查看公开的模型说明</OutLink></p></details>
    </Block>
  </ProfileGate>
</template>
