<script setup>
defineProps({ grade: { type: String, default: '' }, nte: Boolean })
const grades = ['C', 'B', 'A', 'S', 'SS', 'SSS', 'ACE']
</script>
<template>
  <b v-if="grades.includes(grade) || (nte && grade === 'D')" class="gear-grade" :data-grade="grade" :aria-label="'评级 ' + grade">{{ grade }}</b>
</template>
<style scoped>
.gear-grade {
  display:inline-grid; place-items:center; flex:none; width:2.55em; height:1.5em;
  font-size:46px; font-weight:900; line-height:1; letter-spacing:.01em;
  color:#0a1c20; background:#b5c6c8; clip-path:polygon(9% 0,100% 0,91% 100%,0 100%)
}
[data-grade="D"] { background:#9298a7 }
[data-grade="B"] { background:#88d3ff }
[data-grade="A"] { background:var(--t) }
[data-grade^="S"] { background:#ffda85 }
[data-grade="ACE"] { background:linear-gradient(110deg,#ffb472,#fff0aa 50%,#ffbe74) }
</style>
