<script setup>
/** The score at the top of one character, or why there is none; without `total` the score of one piece. See role-score.js. */
defineProps({ total: { type: Object, default: null }, badge: { type: Object, default: null }, unscored: { type: String, default: '未评分' } })
</script>
<template>
  <div v-if="total" class="sc"><div v-if="total.value != null" class="num">{{ total.value }}</div><p><b>{{ total.title }}</b>{{ total.text }}</p></div>
  <div v-else class="pt"><template v-if="badge"><span class="num">{{ badge.value }}</span><template v-if="badge.grade">{{ badge.grade }} 级</template></template><template v-else>{{ unscored }}</template></div>
</template>
