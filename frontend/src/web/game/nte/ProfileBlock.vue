<script setup>
import { computed } from 'vue'
import { gauge } from '../../../nte-charts.js'
import Block from '@/components/Block.vue'
import Facts from '@/components/Facts.vue'
import Meter from '@/components/Meter.vue'
import { useGame } from '../use-game.js'
import Part from './Part.vue'
import { show } from './model.js'

const { snapshots } = useGame()
const data = computed(() => snapshots.value.account?.payload || {})
const facts = computed(() => [['服务器', data.value.server_name], ['UID', data.value.role_id], ['等级', data.value.level], ['世界等级', data.value.world_level], ['大亨等级', data.value.tycoon_level], ['活跃天数', data.value.active_days == null ? null : `${data.value.active_days} 天`], ['角色数', data.value.character_count]])
const owned = computed(() => [['成就', 'achievement'], ['房产', 'house'], ['载具', 'vehicle']].map(([name, key]) => ({ name, ...gauge(data.value[key + '_count'], data.value[key + '_total']) })))
</script>
<template>
  <Block title="账号档案">
    <Part cap="account" name="账号档案">
      <p class="pb-2 text-xl font-semibold [overflow-wrap:anywhere]">{{ show(data.nickname) }}</p>
      <Facts class="border-t" :rows="facts" />
      <ul><li v-for="row in owned" :key="row.name" class="border-b py-2"><p class="mb-1.5 flex justify-between"><span class="text-muted-foreground">{{ row.name }}</span><span><b class="font-medium">{{ show(row.current) }}</b><span class="text-muted-foreground"> / {{ show(row.total) }}</span></span></p><Meter game="nte" :label="row.name" :value="row.current" :max="row.total" /></li></ul>
    </Part>
  </Block>
</template>
