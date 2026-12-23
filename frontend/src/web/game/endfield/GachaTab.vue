<script setup>
import { ref } from 'vue'
import DrawPlanner from '@/tools/DrawPlanner.vue'
import PoolStats from '@/tools/PoolStats.vue'
import DrawReport from './DrawReport.vue'
import MissingSource from './MissingSource.vue'
import PoolDetail from './PoolDetail.vue'
import RecordList from './RecordList.vue'
import SourceNote from './SourceNote.vue'
import { useGacha } from './gacha.js'

const { hypergryph, summary, pools } = useGacha()
const category = ref('')
</script>
<template>
  <div class="flex flex-col gap-8">
    <SourceNote :uses="['hypergryph']" />
    <MissingSource v-if="!hypergryph" need="hypergryph" shows="抽卡规划、干员寻访和武器申领的统计，以及逐条记录" />
    <template v-else>
      <DrawPlanner game="endfield" />
      <DrawReport />
      <template v-if="summary">
        <PoolDetail v-if="pools.length" v-model="category" />
        <PoolStats v-if="summary.analytics" game="endfield" :data="summary.analytics" rarity="六星" hint="点“同步”可以继续补全记录。" />
        <RecordList :category="category" />
      </template>
    </template>
  </div>
</template>
