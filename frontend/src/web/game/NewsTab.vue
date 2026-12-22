<script setup>
import ArticleList from '@/components/ArticleList.vue'
import { useGame } from './use-game.js'
const { snapshots, now } = useGame()
</script>
<template><ArticleList :snapshots="[snapshots.news, snapshots.announcement]" :now="now" /></template>
