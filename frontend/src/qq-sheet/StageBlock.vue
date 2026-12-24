<script setup>
/** A week or a monument: its groups, each with one box per difficulty. */
defineProps({ row: { type: Object, required: true } })
const LOOK = { done: 'y', unknown: 'u' }
</script>
<template><div class="pn wk"><header><h3>{{ row.name }}</h3><div><span v-if="row.value" class="num">{{ row.value }}</span><em>{{ row.unit }}</em></div></header><div v-for="(group, index) in row.groups" :key="index" class="gs"><b>{{ group.name }}</b><div class="d3" :style="{ gridTemplateColumns: `repeat(${group.stages.length || 1},1fr)` }"><span v-for="(stage, place) in group.stages" :key="place" :class="LOOK[stage.state]">{{ stage.name }}</span></div><div class="v"><template v-if="group.value"><span class="num">{{ group.value }}</span>星</template><template v-else>未知</template></div></div></div></template>
