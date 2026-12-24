<script setup>
import DrawHero from './DrawHero.vue'
import MeterBar from './MeterBar.vue'
/** The top of a picture about exploration, challenges, income or property: one number with its bar, or a title. */
const props = defineProps({ snapshot: { type: Object, required: true } })
const { kind, game, display_data: { hero } } = props.snapshot
</script>
<template>
  <DrawHero :kind="kind" :game="game">
    <div class="say free"><h1 v-if="hero.title">{{ hero.title }}</h1><div v-else class="bn"><b>{{ hero.label }}{{ hero.prefix }}</b><span class="num" :class="{ slim: hero.value.length > 7 }">{{ hero.value }}</span><em v-if="hero.unit">{{ hero.unit }}</em></div><MeterBar v-if="hero.bar" :value="hero.now" :max="hero.max" />{{ hero.text }}</div>
  </DrawHero>
</template>
