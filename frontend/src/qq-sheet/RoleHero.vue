<script setup>
import { computed, inject } from 'vue'
import RoleScore from './RoleScore.vue'
import { GAMES } from './games.js'
import { heroPicture } from './portrait.js'
import { nameSize } from './role-sheet.js'
/** The top of one character: its picture, name, level, copies and score. */
const props = defineProps({ role: { type: Object, required: true }, art: { type: String, default: '' }, fallback: { type: String, default: null } })
const pictures = inject('pictures'), picture = computed(() => heroPicture(pictures, props.role.game, props.art, props.fallback, [...props.role.name].length))
const MARKS = { ring: x => `M${x - 19} 29a19 19 0 1 0 38 0a19 19 0 1 0-38 0`, slash: x => `M${x - 6} 10h20l-10 38h-20z`, square: x => `M${x - 17} 12h34v34h-34z` }
const pips = computed(() => Array.from({ length: props.role.pips.of }, (_, index) => ({ path: MARKS[props.role.pips.shape](27 + index * 55), on: index < (props.role.pips.count ?? 0), link: props.role.pips.shape === 'ring' && index < props.role.pips.of - 1 ? `M${48 + index * 55} 29h13` : '' })))
</script>
<template>
  <div class="rh" :class="[GAMES[role.game].style, `is-${picture.kind}`]">
    <div class="sl"><img v-if="picture.smoke" class="sm" :src="picture.smoke" alt=""><img v-if="picture.ground" class="bgs" :src="picture.ground" alt="" :style="{ objectPosition: picture.at }"><img v-if="picture.src" class="ch" :src="picture.src" :alt="role.name" :style="picture.style"></div>
    <!-- What stands close under a word is inside its element: the layout check takes the boxes of two separate texts for an overlap. -->
    <div class="nm" :style="{ fontSize: `${nameSize(role.name)}px` }">{{ role.name }}<p v-if="role.facts.length"><img v-if="role.factIcon && pictures.images.has(role.factIcon)" :src="role.factIcon" alt="">{{ role.facts.join('，') }}</p></div>
    <div class="lv">等级<div class="num" :class="{ w: role.level == null }">{{ role.level ?? '未知' }}</div></div>
    <div class="chain"><svg :width="role.pips.of * 55" height="58" :viewBox="`0 0 ${role.pips.of * 55} 58`"><template v-for="(pip, index) in pips" :key="index"><path :d="pip.path" :class="{ on: pip.on }" stroke-width="4" /><path v-if="pip.link" :d="pip.link" stroke-width="4" /></template></svg><p>{{ role.pips.text }}</p></div>
    <RoleScore v-if="role.score" :total="role.score.total" />
    <div v-else-if="role.obtained" class="sc"><p><b>{{ role.obtained }}</b></p></div>
  </div>
</template>
