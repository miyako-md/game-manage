<script setup>
import { computed } from 'vue'
import { count, fieldLabels, stamp } from '../../../wuwa-display.js'
import { expProgress } from '../../../wuwa-charts.js'
import { Sheet, SheetContent, SheetDescription, SheetHeader, SheetTitle } from '@/components/ui/sheet'
import Facts from '@/components/Facts.vue'
import FieldTree from './FieldTree.vue'
import ShareBars from './ShareBars.vue'
import { fieldsOf } from './fields.js'
import { COLLECTIONS, collections } from './overview.js'

/** Everything the source says about the account. */
const props = defineProps({ account: { type: Object, required: true } })
const open = defineModel('open', { type: Boolean })
const profile = computed(() => props.account.extra?.profile || {}), exp = computed(() => expProgress(profile.value))
const STATS = ['world_level', 'active_days', 'achievement_count', 'achievement_star', 'big_count', 'small_count']
const SHOWN = [...STATS, ...COLLECTIONS.map(([key]) => key), 'unlock', 'level_name', 'next_exp', 'exp_limit', 'creat_time']
const facts = computed(() => [['UID', props.account.extra?.role_id], ['区服', props.account.extra?.server_id], ['注册时间', profile.value.creat_time == null ? null : stamp(profile.value.creat_time)],
  [profile.value.level_name || '联觉等级', props.account.level], ['升级经验', exp.value && `${count(exp.value.cur)} / ${count(exp.value.max)}`], ...STATS.map(key => [fieldLabels[key], profile.value[key] == null ? null : count(profile.value[key])])])
const rest = computed(() => { const parts = fieldsOf(profile.value, SHOWN); return parts.flat.length + parts.nested.length + parts.other.length > 0 })
</script>
<template>
  <Sheet v-model:open="open">
    <SheetContent class="gap-0 data-[side=right]:w-full data-[side=right]:sm:max-w-xl">
      <SheetHeader class="border-b px-5 py-4 pr-12"><SheetTitle class="title text-xl [overflow-wrap:anywhere]">{{ account.nickname || '账号档案' }}</SheetTitle><SheetDescription>来自库街区的账号资料。缺少的内容写“未提供”。</SheetDescription></SheetHeader>
      <div class="line-wuthering_waves flex flex-1 flex-col gap-6 overflow-y-auto overscroll-contain px-5 py-5" tabindex="0" role="region" aria-label="账号资料">
        <Facts :rows="facts" wide />
        <section v-for="group in collections(profile)" :key="group.key"><h3 class="font-semibold">{{ group.title }}</h3><ShareBars v-if="group.rows" class="mt-1" :rows="group.rows" :label="group.title" unit=" 个" /><p v-else class="text-muted-foreground border-b py-2">未提供</p></section>
        <section v-if="rest"><h3 class="mb-1 font-semibold">其他资料</h3><FieldTree :data="profile" :exclude="SHOWN" /></section>
      </div>
    </SheetContent>
  </Sheet>
</template>
