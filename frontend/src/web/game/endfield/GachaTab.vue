<script setup>
import { computed, ref } from 'vue'
import { friendlyDataError } from '../../../cloud-display.js'
import { sceneArt } from '@/app/art.js'
import DrawPlanner from '@/tools/DrawPlanner.vue'
import PoolStats from '@/tools/PoolStats.vue'
import PullInvite from '@/tools/PullInvite.vue'
import PullRound from '@/tools/PullRound.vue'
import PullScreen from '@/tools/PullScreen.vue'
import { cardsOf, figuresOf, roundOf } from '@/tools/pulls.js'
import DrawReport from './DrawReport.vue'
import MissingSource from './MissingSource.vue'
import PoolDetail from './PoolDetail.vue'
import RecordList from './RecordList.vue'
import SourceNote from './SourceNote.vue'
import { useGacha } from './gacha.js'
import { rounds, topPulls } from './pulls.js'

/** How far the current round is, the latest six-stars, then the plan and the records. */
const { hypergryph, reading, view, snapshot, summary, pools, categories } = useGacha()
// The kind of pool chosen in the panel, in the detail and for the single records is one choice.
const category = ref(''), rules = ref(null)
const counted = computed(() => rounds(categories.value, rules.value)), round = computed(() => counted.value.find(row => row.key === category.value) || roundOf(counted.value))
const cards = computed(() => cardsOf(topPulls(pools.value, rules.value)))
const reason = computed(() => friendlyDataError(snapshot.value?.readError || snapshot.value?.error || snapshot.value?.poll_status?.error, snapshot.value?.state))
</script>
<template>
  <div class="flex flex-col gap-8">
    <SourceNote :uses="['hypergryph']" />
    <MissingSource v-if="!hypergryph" need="hypergryph" shows="抽卡规划、干员寻访和武器申领的统计，以及逐条记录" />
    <template v-else>
      <PullScreen game="endfield" title="最近的六星" :busy="reading ? '正在读取抽卡记录' : ''" :cards="cards" :art="[sceneArt('endfield-duo'), sceneArt('endfield')]" :empty="summary ? '记录里还没有六星' : '同步以后，这里显示最近的六星'">
        <PullRound v-if="round" game="endfield" :pools="counted" :pool="round.key" :count="round.count" :least="round.least" :cap="round.cap" caption="抽没出六星" :figures="figuresOf(round)" :note="round.note" @update:pool="key => category = key" />
        <PullInvite v-else :title="reason ? '抽卡记录读取失败' : '还没有抽卡记录'" :text="reason || view.message || (summary ? '来源没有提供卡池明细。' : '点“同步”后显示。')" />
      </PullScreen>
      <DrawPlanner game="endfield" @rules="value => rules = value" />
      <DrawReport v-if="summary">
        <PoolDetail v-if="pools.length" v-model="category" />
        <PoolStats v-if="summary.analytics" :data="summary.analytics" rarity="六星" hint="点“同步”可以继续补全记录。" />
        <RecordList :category="category" />
      </DrawReport>
    </template>
  </div>
</template>
