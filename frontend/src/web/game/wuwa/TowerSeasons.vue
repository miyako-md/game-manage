<script setup>
import { computed, ref, watch } from 'vue'
import { stamp } from '../../../wuwa-display.js'
import { Button } from '@/components/ui/button'
import { Select, SelectContent, SelectGroup, SelectItem, SelectTrigger } from '@/components/ui/select'
import { Spinner } from '@/components/ui/spinner'
import { readAt } from '@/app/format.js'
import Numbers from '../progress/Numbers.vue'
import SeasonBar from './SeasonBar.vue'
import TowerFloors from './TowerFloors.vue'
import { seasonName, starsText, towerSummary } from './combat.js'
/** The tower, one season at a time: the live record and the last reading of every season before. */
const props = defineProps({ seasons: { type: Array, required: true }, history: { type: Object, required: true }, names: Object, now: { type: Number, required: true } })
const FEW = 5, wanted = ref('live'), every = ref(false)
const chosen = computed(() => props.seasons.find(season => season.key === wanted.value) || props.seasons[0])
watch(() => props.seasons.some(season => season.key === wanted.value), there => { if (!there) wanted.value = 'live' })
const many = computed(() => props.seasons.length > 1), rows = computed(() => every.value ? props.seasons : props.seasons.slice(0, FEW)), name = season => seasonName(season, props.now)
const facts = computed(() => {
  const { data, end, live, got, cap, readAt: read } = chosen.value, { floors, ends } = towerSummary(data, props.now)
  return [['深境区星数', got == null ? null : `${got}${cap == null ? '' : ` / ${cap}`}`], ...(floors ? [['满星层数', floors.full == null ? null : `${floors.full} / ${floors.total}`]] : []),
    ...(live && ends ? [['这一期', ends, stamp(end)]] : []), ...(live ? [] : [['最后一次记录', read == null ? null : readAt(read, props.now)]])]
})
const state = computed(() => props.history.state.value)
</script>
<template>
  <div class="flex flex-col gap-5">
    <div v-if="many" class="flex items-center justify-between gap-3"><h3 class="font-semibold">各期成绩</h3><Select v-model="wanted"><SelectTrigger aria-label="看哪一期" class="min-w-44"><span>{{ name(chosen) }}</span></SelectTrigger><SelectContent><SelectGroup><SelectItem v-for="season in seasons" :key="season.key" :value="season.key">{{ name(season) }}</SelectItem></SelectGroup></SelectContent></Select></div>
    <p v-if="state === 'busy' && !many" role="status" class="text-muted-foreground flex items-center gap-2 text-[13.5px]"><Spinner />正在读取以前各期</p>
    <div v-if="state === 'failed'" role="alert" class="flex flex-wrap items-center justify-between gap-x-3 gap-y-1 border-y py-2 text-[13.5px]"><span>以前各期没有读到：{{ history.error.value }}。</span><Button size="sm" variant="outline" class="max-md:min-h-11" @click="history.load()">重新读取</Button></div>
    <div v-if="many" class="-mt-2">
      <ul aria-label="各期深境区星数"><li v-for="season in rows" :key="season.key" class="border-t last:border-b"><button type="button" class="season hover:bg-muted/60 focus-visible:ring-ring/50 grid min-h-11 w-full grid-cols-[6.75rem_minmax(0,1fr)_auto] items-center gap-3 px-2 py-1.5 text-left outline-none focus-visible:ring-3 focus-visible:ring-inset sm:grid-cols-[9rem_minmax(0,1fr)_auto]" :aria-pressed="season === chosen" @click="wanted = season.key"><span :class="season === chosen && 'font-semibold'">{{ name(season) }}</span><SeasonBar :value="season.got" :max="season.cap" /><span class="min-w-16 text-right whitespace-nowrap" :class="season.got == null ? 'text-muted-foreground' : 'num text-lg leading-none'">{{ season.got == null ? '未知' : `${season.got}${season.cap == null ? '' : ` / ${season.cap}`}` }}<span v-if="season.got != null" class="sr-only"> 星</span></span></button></li></ul>
      <div v-if="seasons.length > FEW || history.more.value" class="mt-2 flex flex-wrap gap-2"><Button v-if="seasons.length > FEW" size="sm" variant="ghost" :aria-expanded="every" @click="every = !every">{{ every ? '只看最近几期' : `全部 ${seasons.length} 期` }}</Button><Button v-if="history.more.value" size="sm" variant="ghost" :disabled="state === 'busy'" @click="every = true; history.older()">再读更早的记录</Button></div>
    </div>
    <template v-if="chosen.data">
      <Numbers :rows="facts" />
      <TowerFloors :data="chosen.data" :names="names" />
      <p v-if="!chosen.live" class="text-muted-foreground text-[13px]">这是这一期最后一次记录的成绩，之后有没有再打没有记录。</p>
    </template>
    <p v-else class="text-muted-foreground border-y py-4">来源没有提供本期的记录。</p>
    <p v-if="state === 'ready' && !many" class="text-muted-foreground text-[13px]">还没有以前各期的记录。这一期结束后，成绩会留在这里。</p>
  </div>
</template>
<style scoped>
.season[aria-pressed="true"] { background: color-mix(in oklab, var(--line) 12%, transparent); box-shadow: inset 3px 0 0 var(--line); }
</style>
