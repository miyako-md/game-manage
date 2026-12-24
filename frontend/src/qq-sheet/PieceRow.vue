<script setup>
import { computed, inject } from 'vue'
import RoleScore from './RoleScore.vue'
/** One worn piece: its picture or shape, main rows, score, and minor rows with the effective ones in white. */
const props = defineProps({ piece: { type: Object, required: true } })
const { images, failed } = inject('pictures')
// Two columns hold five characters; a longer name takes the whole width, after the others.
const wide = row => [...row.name].length > 5
const rows = computed(() => props.piece.sub && [...props.piece.sub.filter(row => !wide(row)), ...props.piece.sub.filter(wide)])
</script>
<template>
  <div class="pn ec">
    <div class="im"><img v-if="images.has(piece.icon) && !failed.has(piece.icon)" :src="piece.icon" alt=""><div v-else-if="piece.cells" class="cells"><p v-for="(line, index) in piece.cells" :key="index"><i v-for="(cell, place) in line" :key="place" :class="{ on: cell }"></i></p></div><div v-else class="no"></div><span v-if="piece.tag">{{ piece.tag }}</span></div>
    <div class="pc">{{ piece.name }}<div v-for="(row, index) in piece.main" :key="index" class="ma"><span v-if="index">{{ row.name }} {{ row.value }}</span><template v-else>{{ row.name }} {{ row.value }}</template></div><RoleScore :badge="piece.badge" :unscored="piece.unscored" /></div>
    <div v-if="rows" class="su"><p v-for="(row, index) in rows" :key="index" :class="{ ok: row.good, wide: wide(row) }">{{ row.name }}<span class="num">{{ row.value }}</span></p></div><div v-else class="s">没有副词条数据</div>
  </div>
</template>
