<script setup>
import { computed } from 'vue'
import Notice from '@/components/Notice.vue'
import { useGame } from '../use-game.js'
import { fallbackNote } from './sources.js'
/** Warns when this page shows data of an entry that is not paired with the selected character. */
const props = defineProps({ uses: { type: Array, required: true } })
const { sources, account } = useGame()
const text = computed(() => fallbackNote(sources.value, account.value, props.uses))
</script>
<template><Notice v-if="text" title="数据来自另一个入口">{{ text }}</Notice></template>
