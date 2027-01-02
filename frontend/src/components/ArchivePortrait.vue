<script setup>
import { computed, inject, ref } from 'vue'
import { archivePortrait } from '../archive-art.js'

const props = defineProps({ game:String, row:Object, size:{ type:Number, default:38 } })
const hidePrivate = inject('archivePrivateTrial', null)
const src = computed(() => hidePrivate?.value ? '' : archivePortrait(props.game, props.row))
const failed = ref('')
</script>
<template>
  <span class="archive-portrait" :class="game" :style="{'--portrait-size': size + 'px'}" aria-hidden="true">
    <img referrerpolicy="no-referrer" v-if="src && failed !== src" :key="src" :src="src" alt="" loading="lazy" decoding="async"
      @error="failed=$event.currentTarget.src"/>
    <span v-else>{{ row.name?.slice(0,1) || '✦' }}</span>
  </span>
</template>
<style scoped>
.archive-portrait {
  display:inline-grid; place-items:center; width:var(--portrait-size); height:var(--portrait-size);
  max-width:100%; aspect-ratio:1; flex:none; isolation:isolate; border-radius:25%; overflow:hidden;
  position:relative; vertical-align:middle; color:white; font-weight:600; font-size:14px;
  background:linear-gradient(140deg,#2c4049,#738991);
}
.archive-portrait.star_rail {background:linear-gradient(140deg,#282b4c,#816894)}
.archive-portrait::after {content:''; position:absolute; inset:0; border-radius:inherit; box-shadow:inset 0 0 0 1px #80808030}
.archive-portrait img {display:block; position:absolute; inset:0; width:100%; height:100%; object-fit:cover}
.archive-portrait.star_rail img {transform:scale(1.14); transform-origin:50% 36%}
</style>
