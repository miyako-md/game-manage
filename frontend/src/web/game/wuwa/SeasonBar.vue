<script setup>
import { computed } from 'vue'
import StarBar from '../progress/StarBar.vue'
/** The stars of a season, one cell for the three stars of a floor. The number stands beside it, so this is only looked at. */
const props = defineProps({ value: Number, max: Number })
const cells = computed(() => props.max > 0 && props.max % 3 === 0 && props.max <= 45 ? Array.from({ length: props.max / 3 }, (_, index) => Math.max(0, Math.min(3, (props.value ?? 0) - index * 3)) / 3 * 100) : null)
</script>
<template>
  <span aria-hidden="true"><span v-if="cells" class="flex gap-[3px]"><i v-for="(share, index) in cells" :key="index" class="bg-track h-2.5 flex-1 overflow-hidden rounded-[2px]"><i class="block h-full bg-(--line)" :style="{ width: share + '%' }" /></i></span><StarBar v-else-if="max != null" :value="value" :max="max" label="深境区星数" game="wuthering_waves" /></span>
</template>
