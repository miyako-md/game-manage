<script setup>
import { computed, ref, watch } from 'vue'
import { count, value } from '../../../wuwa-display.js'
import { Sheet, SheetContent, SheetDescription, SheetHeader, SheetTitle } from '@/components/ui/sheet'
import ShareBars from './ShareBars.vue'
import ChallengeGuides from './ChallengeGuides.vue'
import TeamList from './TeamList.vue'
import TowerFloors from './TowerFloors.vue'
import { MODES, halvesOf, teamOf } from './combat.js'

/** Details of one mode: all tower floors, every record of one boss, both halves of one slash challenge, or the community guides. */
const props = defineProps({ opened: Object, payload: { type: Object, required: true }, names: Object, bosses: { type: Array, required: true }, zones: { type: Array, required: true } })
const emit = defineEmits(['close']), shown = ref(null)
watch(() => props.opened, next => { if (next) shown.value = next }, { immediate: true })
const boss = computed(() => props.bosses.find(group => group.key === shown.value?.boss)), zone = computed(() => props.zones[shown.value?.challenge?.[0]]), challenge = computed(() => zone.value?.challenges[shown.value.challenge[1]])
const title = computed(() => shown.value.view === 'guides' ? `${MODES[shown.value.mode]}攻略` : boss.value?.name || challenge.value?.challenge_name || MODES[shown.value.mode])
const about = computed(() => shown.value.view === 'guides' ? '社区作者的攻略，不是官方内容。' : boss.value ? `战术全息，${boss.value.records.length} 条记录` : zone.value ? `冥歌海墟，${zone.value.name}` : '每一层的星数和队伍')
</script>
<template>
  <Sheet :open="!!opened" @update:open="open => { if (!open) emit('close') }">
    <SheetContent class="gap-0 data-[side=right]:w-full data-[side=right]:sm:max-w-2xl">
      <template v-if="shown">
        <SheetHeader class="border-b px-5 py-4 pr-12"><SheetTitle class="text-xl">{{ title }}</SheetTitle><SheetDescription>{{ about }}</SheetDescription></SheetHeader>
        <div class="line-wuthering_waves flex-1 overflow-y-auto overscroll-contain px-5 py-5" tabindex="0" role="region" :aria-label="title">
          <ChallengeGuides v-if="shown.view === 'guides'" :key="shown.mode" :mode="shown.mode" :bosses="bosses.filter(group => group.named).map(group => group.name)" />
          <TowerFloors v-else-if="shown.mode === 'tower'" :data="payload.tower?.data" :names="names" />
          <ul v-else-if="boss" class="border-t"><li v-for="(record, index) in boss.records" :key="index" class="border-b py-3"><p class="flex flex-wrap gap-x-6"><span>难度 <b class="text-lg font-semibold">{{ value(record.difficulty) }}</b></span><span>首领等级 <b class="text-lg font-semibold">{{ value(record.boss_level) }}</b></span><span>通关时间 <b class="text-lg font-semibold">{{ value(record.pass_time) }}</b></span></p><TeamList class="mt-2" :team="teamOf(record)" :names="names" /></li></ul>
          <template v-else-if="challenge">
            <p class="flex flex-wrap items-baseline gap-x-6"><span><b class="text-2xl font-semibold">{{ count(challenge.score) }}</b> 分</span><span>评级 <b class="text-lg font-semibold">{{ value(challenge.rank) }}</b></span></p>
            <ShareBars v-if="halvesOf(challenge).length > 1" class="mt-3" :rows="halvesOf(challenge).map(half => ({ label: half.name, value: half.score }))" label="各半场的得分" unit=" 分" />
            <ul class="mt-3 border-t"><li v-for="half in halvesOf(challenge)" :key="half.name" class="border-b py-3"><p class="font-medium">{{ half.name }}<span v-if="halvesOf(challenge).length === 1" class="ml-2 font-normal">{{ half.score == null ? '得分未知' : `${count(half.score)} 分` }}</span></p><TeamList class="mt-1.5" :team="half.team" :names="names" /></li></ul>
            <p v-if="!halvesOf(challenge).length" class="text-muted-foreground border-b py-3">来源没有提供半场记录。</p>
          </template>
          <p v-else class="text-muted-foreground">这条记录已经不在最新的数据里。</p>
        </div>
      </template>
    </SheetContent>
  </Sheet>
</template>
