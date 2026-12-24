<script setup>
// A number stands close under its label, so it is inside the label's element: see RoleHero.vue.
/** Up to three numbers beside each other. What is unknown has no box. */
defineProps({ rows: { type: Array, required: true } })
</script>
<template>
  <div class="st3" :style="{ gridTemplateColumns: `repeat(${Math.max(rows.length, 1)},minmax(0,1fr))` }"><div v-for="row in rows" :key="row.label" class="pn">{{ row.label }}<div><i v-if="row.prefix" class="pre">{{ row.prefix }}</i><span class="num" :class="{ slim: row.value.length > 5 }">{{ row.value }}</span><i>{{ row.unit }}</i></div></div></div>
</template>
