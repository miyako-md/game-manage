<script setup>
import { passText, stagesText, starsText } from './challenges.js'
import { rows } from './profile.js'
defineProps({ groups: Array })
const TONE = { true: 'text-ok font-medium', false: '' }
</script>
<template>
  <section v-for="(group, index) in rows(groups)" :key="index" class="mt-3 first:mt-0"><h4 class="flex flex-wrap items-baseline justify-between gap-x-3 border-b pb-1"><span class="font-medium [overflow-wrap:anywhere]">{{ group.name || `关卡组 ${index + 1}` }}</span><span class="text-muted-foreground text-[13px]">{{ starsText(group.stars) }}，{{ stagesText([group]) }}</span></h4>
    <ul><li v-for="(stage, number) in rows(group.stages)" :key="number" class="grid grid-cols-[4rem_minmax(0,1fr)_auto] gap-x-3 border-b py-1.5"><span class="text-muted-foreground">{{ stage.difficulty || '难度未知' }}</span><span class="[overflow-wrap:anywhere]">{{ stage.name || '未命名关卡' }}</span><span :class="TONE[stage.passed] ?? 'text-muted-foreground'">{{ passText(stage.passed) }}</span></li></ul>
  </section>
</template>
