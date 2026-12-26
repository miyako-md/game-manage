<script setup>
import { gameOf } from '@/app/games.js'
import { displayBeijing } from '../../time.js'
import { statuses, kinds } from './checkin.js'

const props = defineProps({ items: Array, accounts: Array })
function target(item) {
  const accounts = props.accounts.filter(row => row.game === item.game)
  const index = accounts.findIndex(row => row.account_id === item.account_id)
  const role = accounts[index]?.roles.find(row => row.role_id === item.role_id)
  return [gameOf(item.game)?.display_name, kinds[item.kind], index >= 0 && '账号 ' + (index + 1), role?.display_name].filter(Boolean).join(' · ')
}
</script>
<template>
  <ul class="divide-y text-sm [overflow-wrap:anywhere]">
    <li v-for="(item, index) in items" :key="index" class="flex flex-wrap justify-between gap-x-4 gap-y-1 py-2">
      <div>{{ target(item) }}<p v-if="item.executed_at" class="text-muted-foreground text-xs">{{ displayBeijing(item.executed_at) }}</p></div>
      <div>{{ statuses[item.status] || '待确认' }}<p v-if="item.rewards?.length" class="text-muted-foreground">{{ item.rewards.join('、') }}</p></div>
    </li>
  </ul>
</template>
