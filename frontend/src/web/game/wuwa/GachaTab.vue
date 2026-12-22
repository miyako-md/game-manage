<script setup>
import DataState from '@/components/DataState.vue'
import DrawPlanner from '@/tools/DrawPlanner.vue'
import GachaRecords from './GachaRecords.vue'
import { useWuwa } from './data.js'
const { snaps, accountKey, now, id } = useWuwa()
</script>
<template>
  <div class="flex flex-col gap-8">
    <DrawPlanner :game="id" />
    <!-- The archive belongs to one game account, so it waits for the profile that names it. -->
    <GachaRecords v-if="accountKey" :key="accountKey" :account-key="accountKey" />
    <DataState v-else :snapshot="snaps.account" name="账号档案" :empty="!snaps.account?.reading || undefined" empty-text="账号档案没有写明角色和区服，无法读取抽卡记录" :now="now" />
  </div>
</template>
