<script setup>
import ArticleList from '@/components/ArticleList.vue'
import { useGame } from './use-game.js'
const { id, snapshots, now } = useGame()
</script>
<template><ArticleList :game="id" :snapshots="[snapshots.news, snapshots.announcement]" :now="now" /></template>
