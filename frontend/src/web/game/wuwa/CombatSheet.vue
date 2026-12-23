<script setup>
import { computed, ref, watch } from 'vue'
import { ChevronDownIcon } from '@lucide/vue'
import { count, value } from '../../../wuwa-display.js'
import { namedIcon } from '../../../wuwa-icons.js'
import { Badge } from '@/components/ui/badge'
import { Sheet, SheetContent, SheetDescription, SheetHeader, SheetTitle } from '@/components/ui/sheet'
import Numbers from '../progress/Numbers.vue'
import StarBar from '../progress/StarBar.vue'
import ChallengeGuides from './ChallengeGuides.vue'
import GameIcon from './GameIcon.vue'
import TeamList from './TeamList.vue'
import TowerFloors from './TowerFloors.vue'
import { MODES, clearTime, halvesOf, teamOf } from './combat.js'

/** Everything behind one card: all tower floors, every boss with its difficulties, every slash challenge with its halves, or the community guides. */
const props = defineProps({ opened: Object, payload: { type: Object, required: true }, names: Object, tower: { type: Object, required: true }, bosses: { type: Array, required: true }, zones: { type: Array, required: true } })
const emit = defineEmits(['close']), shown = ref(null)
watch(() => props.opened, next => { if (next) shown.value = next }, { immediate: true })
const guides = computed(() => shown.value.view === 'guides'), title = computed(() => `${MODES[shown.value.mode]}${guides.value ? '攻略' : ''}`)
const ABOUT = { tower: '每一层的星数和队伍', hologram: '每位首领的各个难度', slash: '每一关的得分、评级和队伍' }
const facts = computed(() => { const { stars, floors, ends } = props.tower; return [['深境区星数', stars.got == null ? null : `${stars.got} / ${value(stars.cap)}`], ...(floors ? [['满星层数', floors.full == null ? null : `${floors.full} / ${floors.total}`]] : []), ...(ends ? [['这一期', ends]] : [])] })
const groups = computed(() => [...props.bosses].sort((a, b) => !a.best - !b.best))
const bossText = boss => !boss.best ? `${boss.records.length} 个难度，没有通关记录` : [`最高通关难度 ${value(boss.best.difficulty)}`, clearTime(boss.best)].filter(Boolean).join('，')
</script>
<template>
  <Sheet :open="!!opened" @update:open="open => { if (!open) emit('close') }">
    <SheetContent class="gap-0 data-[side=right]:w-full data-[side=right]:sm:max-w-2xl">
      <template v-if="shown">
        <SheetHeader class="border-b px-5 py-4 pr-12"><SheetTitle class="title text-xl">{{ title }}</SheetTitle><SheetDescription>{{ guides ? '社区作者的攻略，不是官方内容。' : ABOUT[shown.mode] }}</SheetDescription></SheetHeader>
        <div class="line-wuthering_waves flex-1 overflow-y-auto overscroll-contain px-5 py-5" tabindex="0" role="region" :aria-label="title">
          <ChallengeGuides v-if="guides" :key="shown.mode" :mode="shown.mode" :bosses="bosses.filter(group => group.named).map(group => group.name)" />
          <template v-else-if="shown.mode === 'tower'"><Numbers class="mb-5" :rows="facts" /><TowerFloors :data="payload.tower?.data" :names="names" /></template>
          <template v-else-if="shown.mode === 'hologram'">
            <p class="text-muted-foreground mb-3 text-[13px]">来源给出通关时间或队伍的难度才算通关记录，其余的不代表没有打过。</p>
            <details v-for="boss in groups" :key="boss.key" class="group/boss border-b first-of-type:border-t">
              <summary class="focus-visible:ring-ring/50 flex min-h-14 cursor-pointer list-none items-center gap-3 rounded-sm py-2 outline-none focus-visible:ring-3 [&::-webkit-details-marker]:hidden"><GameIcon :candidates="[namedIcon('echoes', boss.name)].filter(Boolean)" :name="boss.name" /><span class="min-w-0 flex-1"><span class="block font-semibold [overflow-wrap:anywhere]">{{ boss.name }}</span><span class="text-muted-foreground block text-[13px]">{{ bossText(boss) }}</span></span><ChevronDownIcon class="text-muted-foreground size-4 shrink-0 transition-transform group-open/boss:rotate-180" aria-hidden="true" /></summary>
              <ul class="pb-3 pl-12"><li v-for="(record, index) in boss.records" :key="index" class="border-t py-2.5"><p class="flex flex-wrap items-baseline gap-x-5"><b class="font-semibold">难度 {{ value(record.difficulty) }}</b><span class="text-muted-foreground text-[13px]">首领等级 {{ value(record.boss_level) }}</span><span class="text-[13px]" :class="!clearTime(record) && 'text-muted-foreground'">通关时间{{ clearTime(record) ? ` ${clearTime(record)}` : '未提供' }}</span></p><TeamList v-if="teamOf(record).length" class="mt-1.5" :team="teamOf(record)" :names="names" /></li></ul>
            </details>
          </template>
          <section v-for="(zone, index) in zones" v-else :key="index" class="mt-7 first:mt-0" :aria-label="zone.name">
            <div class="flex flex-wrap items-baseline justify-between gap-x-4"><h3 class="text-base font-semibold">{{ zone.name }}<Badge v-if="zone.best" variant="secondary" class="ml-2">最高评级 {{ zone.best }}</Badge></h3><p><span v-if="zone.all_score == null" class="text-muted-foreground">未知</span><b v-else class="num text-2xl">{{ count(zone.all_score) }}</b><span class="text-muted-foreground"> / {{ count(zone.max_score) }}</span></p></div>
            <StarBar class="mt-1.5" :value="zone.all_score" :max="zone.max_score" game="wuthering_waves" :label="zone.name + '的得分'" />
            <ul class="mt-2"><li v-for="(challenge, number) in zone.challenges" :key="number" class="border-b py-3">
              <p class="flex items-baseline justify-between gap-3"><span class="font-medium [overflow-wrap:anywhere]">{{ challenge.challenge_name || `挑战 ${number + 1}` }}</span><span class="shrink-0"><b :class="challenge.score == null ? 'text-muted-foreground font-normal' : 'font-semibold'">{{ challenge.score == null ? '得分未知' : count(challenge.score) }}</b><span class="ml-3" :class="challenge.rank == null ? 'text-muted-foreground' : 'font-semibold text-(--line-text)'">{{ challenge.rank == null ? '未评级' : challenge.rank }}</span></span></p>
              <div v-for="half in halvesOf(challenge)" :key="half.name" class="mt-2 grid grid-cols-[4.5rem_minmax(0,1fr)] sm:grid-cols-[7.5rem_minmax(0,1fr)] items-center gap-3"><span class="text-muted-foreground text-[13px]">{{ half.name }}<br />{{ half.score == null ? '得分未知' : `${count(half.score)} 分` }}</span><TeamList :team="half.team" :names="names" /></div>
            </li></ul>
            <p v-if="!zone.challenges.length" class="text-muted-foreground border-b py-3">来源没有提供关卡记录。</p>
          </section>
        </div>
      </template>
    </SheetContent>
  </Sheet>
</template>
