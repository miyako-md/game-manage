<script setup>
import MeterBar from './MeterBar.vue'
/** Where an income came from, the largest source first. */
defineProps({ sources: { type: Object, required: true } })
</script>
<template>
  <div v-if="sources.rows.length" class="pn src"><div v-for="(row, index) in sources.rows" :key="index">{{ row.name }}<MeterBar :value="row.now" :max="row.max" /><span v-if="row.now == null" class="q">数量未知</span><template v-else><span class="num" :class="{ slim: row.value.length > 9 }">{{ row.value }}</span><span class="num p">{{ row.share }}</span></template></div></div>
  <div v-else class="pn bare"><b>来源没有给出明细</b></div>
  <p v-if="sources.more" class="s under">{{ sources.more }}</p>
</template>
