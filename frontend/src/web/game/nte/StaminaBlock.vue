<script setup>
import { computed } from 'vue'
import Block from '@/components/Block.vue'
import { readAt } from '@/app/format.js'
import CycleCards from '../progress/CycleCards.vue'
import { useGame } from '../use-game.js'
import Part from './Part.vue'
import { useExpired } from './expired.js'
import { dayCards } from './model.js'

const { snapshots, now } = useGame(), expired = useExpired()
const cards = computed(() => dayCards(snapshots.value, { expired: expired.value, now: now.value }))
const at = computed(() => snapshots.value.stamina?.payload?.updated_at || snapshots.value.stamina?.fetched_at)
</script>
<template>
  <Block title="日常和周常" plain :note="at ? `${readAt(at, now)} 更新` : ''"><Part cap="stamina" name="日常和周常"><CycleCards :cards="cards" /></Part></Block>
</template>
