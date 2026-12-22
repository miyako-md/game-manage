<script setup>
import { computed } from 'vue'
import { gameAddress } from '@/app/router.js'
import { Button } from '@/components/ui/button'
import Block from '@/components/Block.vue'
import Notice from '@/components/Notice.vue'
import { failedPools, useGacha } from './gacha.js'
import { shown, timeOf } from './profile.js'
import { isOutdated } from './sources.js'
/** The draw record in short, for the overview. */
const { view, reading, summary, report, kinds, snapshot } = useGacha()
const coverage = computed(() => report.value?.pending === true ? '还有记录没有同步完' : report.value?.pending === false ? '本轮同步完成' : '记录是否完整未知')
const failed = computed(() => failedPools(summary.value).length)
</script>
<template>
  <Block title="寻访摘要" :note="view.account ? `鹰角通行证，${view.account.nickname || '昵称未知'}，角色编号 ${view.account.role_id}` : ''">
    <template #actions><Button as="a" size="sm" variant="outline" :href="gameAddress('endfield', 'gacha')">查看抽卡统计</Button></template>
    <p v-if="reading" role="status" class="text-muted-foreground">正在读取抽卡记录</p>
    <template v-else-if="summary">
      <Notice v-if="isOutdated(snapshot)" class="mb-3">抽卡记录没有更新，显示上次的数据。</Notice>
      <ul v-if="kinds.length" class="grid gap-x-10 sm:grid-cols-2"><li v-for="kind in kinds" :key="kind.kind" class="border-b py-2.5"><p class="text-muted-foreground text-[13px]">{{ kind.label }}</p><p><b class="text-2xl font-semibold">{{ shown(kind.total) }}</b>{{ kind.total == null ? '' : ' 抽' }}</p><p class="text-[13px]">六星 {{ shown(kind.six_star) }}，五星 {{ shown(kind.five_star) }}，平均出六星 {{ kind.pace.average == null ? '—' : `${kind.pace.average} 抽` }}</p></li></ul>
      <p v-else>已记录 <b class="text-2xl font-semibold">{{ shown(report?.total ?? summary.total) }}</b> 次，来源没有提供卡池明细。</p>
      <p class="text-muted-foreground mt-2 text-[13px]">干员寻访和武器申领使用不同的资源，不相加。{{ coverage }}，同步于 {{ timeOf(view.snapshot.fetched_at) }}（北京时间）。{{ failed ? `${failed} 个卡池读取失败，详见抽卡统计。` : '' }}</p>
    </template>
    <p v-else class="text-muted-foreground">{{ view.message || '还没有同步抽卡记录，点“同步”后显示。' }}</p>
  </Block>
</template>
