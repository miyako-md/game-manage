<script setup>
import { computed } from 'vue'
import { gauge } from '../../../nte-charts.js'
import Block from '@/components/Block.vue'
import Ring from '@/components/Ring.vue'
import { sceneArt } from '@/app/art.js'
import Numbers from '../progress/Numbers.vue'
import { useGame } from '../use-game.js'
import Part from './Part.vue'
import { percent, show } from './model.js'

const { snapshots } = useGame()
const data = computed(() => snapshots.value.account?.payload || {})
const facts = computed(() => [['等级', data.value.level], ['世界等级', data.value.world_level], ['大亨等级', data.value.tycoon_level], ['活跃天数', data.value.active_days], ['角色数', data.value.character_count]])
const owned = computed(() => [['成就', 'achievement'], ['房产', 'house'], ['载具', 'vehicle']].map(([name, key]) => ({ name, ...gauge(data.value[key + '_count'], data.value[key + '_total']) })))
</script>
<template>
  <Block title="账号档案" :art="sceneArt('nte-city-4')">
    <Part cap="account" name="账号档案">
      <p class="text-lg font-semibold [overflow-wrap:anywhere]">{{ show(data.nickname) }}</p>
      <p class="text-muted-foreground text-[13px]">{{ data.server_name || '服务器未提供' }}，UID {{ data.role_id || '未提供' }}</p>
      <Numbers class="mt-3.5" :rows="facts" />
      <ul class="mt-4 flex flex-wrap gap-x-8 gap-y-3"><li v-for="row in owned" :key="row.name" class="flex items-center gap-3"><Ring :value="row.current" :max="row.total" :size="48" :label="row.name"><span class="num text-[13px]" aria-hidden="true">{{ percent(row) }}</span></Ring><p><span class="text-muted-foreground block text-[13px]">{{ row.name }}</span><b class="font-semibold">{{ show(row.current) }}</b><span class="text-muted-foreground"> / {{ show(row.total) }}</span></p></li></ul>
    </Part>
  </Block>
</template>
