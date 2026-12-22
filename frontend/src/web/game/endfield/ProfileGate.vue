<script setup>
import DataState from '@/components/DataState.vue'
import MissingSource from './MissingSource.vue'
import SourceNote from './SourceNote.vue'
import { timeOf } from './profile.js'
import { useSources } from './sources.js'
/** The frame of every tab that shows the Skland profile: which entry it is, what is missing, and when it was read. */
defineProps({ shows: { type: String, required: true } })
const { skland, profile, report, outdated, now } = useSources()
</script>
<template>
  <div class="flex flex-col gap-8">
    <SourceNote :uses="['skland']" />
    <MissingSource v-if="!skland" need="skland" :shows="shows" />
    <DataState v-else :snapshot="profile" name="森空岛档案" :now="now">
      <slot :report="report" :outdated="outdated" />
      <p class="text-muted-foreground text-[13px]">来自森空岛档案{{ outdated ? '，正在显示已有资料，等待更新' : '' }}。游戏内观测于 {{ timeOf(report.observed_at) }}，同步于 {{ timeOf(profile.fetched_at || report.fetched_at) }}（北京时间）。</p>
    </DataState>
  </div>
</template>
