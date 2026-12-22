<script setup>
import { computed } from 'vue'
import { driveCells, driveShape } from '../../../nte-drive-shapes.js'
/** The cells a drive fills on the board, read from its id. An unknown shape shows only how many cells it has. */
const props = defineProps({ id: String })
const rows = computed(() => driveShape(props.id) || (driveCells(props.id) ? [Array(driveCells(props.id)).fill(true)] : null))
const label = computed(() => driveShape(props.id) ? `形状，占 ${driveCells(props.id)} 格` : driveCells(props.id) ? `占 ${driveCells(props.id)} 格，形状未知` : '形状未知')
</script>
<template><span role="img" :aria-label="label" class="inline-flex h-fit flex-col gap-0.5"><span v-for="(row, y) in rows || []" :key="y" class="flex gap-0.5"><i v-for="(filled, x) in row" :key="x" class="size-2.5 rounded-[2px]" :class="filled && 'bg-(--line)'" /></span><span v-if="!rows" class="text-muted-foreground">—</span></span></template>
