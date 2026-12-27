<script setup>
const original = defineModel({ type: Boolean, default: false })
defineProps({ editing: Boolean })
</script>
<template>
  <div class="equipment-mode">
    <div class="segmented" role="group" aria-label="装备评分方式">
      <button type="button" :disabled="editing" :aria-pressed="!original" @click="original = false">管家推荐</button>
      <button type="button" :aria-pressed="original" @click="original = true">原有评分</button>
    </div>
    <span v-if="!original">★ 高权重　◆ 低权重</span>
  </div>
</template>
<style scoped>
.equipment-mode {display:flex;flex-wrap:wrap;align-items:center;gap:8px 16px;margin-block:10px;font-size:13px}
</style>
