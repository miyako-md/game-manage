<script setup>
import { computed, ref } from 'vue'
import { friendlyDataError } from '../../../cloud-display.js'
import Block from '@/components/Block.vue'
import { sceneArt } from '@/app/art.js'
import { readAt } from '@/app/format.js'
import ModeCard from '../progress/ModeCard.vue'
import ChallengeSheet from './ChallengeSheet.vue'
import MissingSource from './MissingSource.vue'
import SourceNote from './SourceNote.vue'
import { NAMES, cardRows, challengeView } from './challenges.js'
import { useSources } from './sources.js'

const ART = { war: 'endfield-echo', monument: 'endfield-steel', crisis: 'endfield-figure' }
const { skland, combat, now } = useSources(), opened = ref('')
const reports = computed(() => Object.fromEntries(Object.keys(NAMES).map(kind => [kind, challengeView(combat.value, kind)])))
const problem = computed(() => friendlyDataError(combat.value?.readError || combat.value?.error || combat.value?.poll_status?.error, combat.value?.state))
const cards = computed(() => Object.entries(NAMES).map(([kind, title]) => {
  const report = reports.value[kind], rows = report.available ? cardRows(report, kind) : [], read = report.fetched_at ? `${readAt(report.fetched_at, now.value)} 更新` : ''
  if (rows.length) return { kind, title, when: read, rows, picture: sceneArt(ART[kind]), focus: kind === 'crisis' ? '100% 18%' : undefined, opens: true, alert: problem.value || report.stale ? `这次没有更新，显示的是旧数据。${problem.value}` : '' }
  if (combat.value?.reading && !combat.value.payload) return { kind, title, badge: '正在读取' }
  if (report.supported === false) return { kind, title, when: read, badge: '不支持', text: '当前账号读不到这项挑战。' }
  if (report.available) return { kind, title, when: read, badge: '暂无同步数据', text: '来源这次没有返回内容，不代表没有打过。' }
  return problem.value || report.failed ? { kind, title, badge: '读取失败', text: problem.value || '还没有成功读取过。' } : { kind, title, when: '还没有数据', badge: '暂无同步数据', text: '点“同步”后再看。没有数据不代表没有打过。' }
}))
</script>
<template>
  <div class="flex flex-col gap-6">
    <SourceNote :uses="['skland']" />
    <MissingSource v-if="!skland" need="skland" shows="战争回响、影拓丰碑和危机合约的记录" />
    <Block v-else title="挑战" plain>
      <div class="grid gap-3.5 md:gap-[18px] lg:grid-cols-[1.45fr_1fr_1fr]"><ModeCard v-for="{ kind, ...card } in cards" :key="kind" v-bind="card" game="endfield" @open="opened = kind" /></div>
      <ChallengeSheet :kind="opened" :reports="reports" @close="opened = ''" />
    </Block>
  </div>
</template>
