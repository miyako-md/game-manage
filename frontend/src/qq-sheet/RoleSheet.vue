<script setup>
import { computed, inject } from 'vue'
import { parseBeijingTime } from '../calendar.js'
import BigStats from './BigStats.vue'
import GameMark from './GameMark.vue'
import PieceRow from './PieceRow.vue'
import RoleHero from './RoleHero.vue'
import SkillRow from './SkillRow.vue'
import { readRole } from './role-sheet.js'

const props = defineProps({ snapshot: { type: Object, required: true } })
const { game, display_data: data } = props.snapshot, role = readRole(props.snapshot, parseBeijingTime(props.snapshot.as_of))
const pictures = inject('pictures'), icon = src => src && pictures.images.has(src) && !pictures.failed.has(src) ? src : ''
const equipmentIcons = computed(() => role.equipment?.some(row => icon(row.icon)))
</script>
<template>
  <RoleHero :role="role" :art="data.art" :fallback="data.fallback_url" />
  <section v-if="role.bare" class="next"><div class="pn bare"><b>只有基础信息</b><p>{{ { wuthering_waves: '属性、武器、技能和声骸还没有读到。在网站上打开这名角色，读到以后再查。', nte: '属性、弧盘、战技和卡带还没有读到。', endfield: '武器、技能和装备还没有读到。' }[game] }}</p></div></section>
  <template v-else>
    <section v-if="game !== 'endfield'" class="next"><BigStats v-if="role.big.length || role.rest.length" :big="role.big" :rest="role.rest" :zeros="role.zeros" /><div v-else class="pn s">没有属性数据</div></section>
    <section :class="{ next: game === 'endfield' }">
      <h2><GameMark :game="game" />{{ role.gearTitle }}</h2>
      <div v-if="role.gear" class="pn wp"><img v-if="icon(role.gear.icon)" :src="role.gear.icon" alt=""><div><b>{{ role.gear.name }}</b><p>{{ role.gear.text }}</p><p v-if="role.gear.stats.length"><span v-for="(row, index) in role.gear.stats" :key="index" class="st1">{{ row.name }}<span class="num">{{ row.value }}</span></span></p></div></div>
      <div v-else class="pn s">{{ role.noGear }}</div>
      <div v-if="role.gem" class="pn gem"><b>{{ role.gem.name }}</b><p v-for="(term, index) in role.gem.terms" :key="index">{{ term.name }}<span v-if="term.value" class="num">{{ term.value }}</span><span v-else class="s">等级未知</span></p></div>
      <SkillRow v-if="role.skills.length" :skills="role.skills" /><div v-else class="pn s gap">没有技能数据</div>
      <p v-if="role.mastery" class="s under">{{ role.mastery }}</p>
    </section>
    <section v-if="role.pieces">
      <h2><GameMark :game="game" />{{ role.piecesTitle }}<small v-if="role.score.marked">白字为有效词条</small></h2>
      <PieceRow v-for="piece in role.pieces" :key="piece.id" :piece="piece" /><div v-if="!role.pieces.length" class="pn s" :class="{ low: role.set }">{{ role.noPieces }}</div>
      <div v-if="role.set" class="pn set"><img v-if="icon(role.set.icon)" :src="role.set.icon" alt=""><div>{{ role.set.text }}<template v-if="role.set.note"><br><span class="s">{{ role.set.note }}</span></template></div></div>
    </section>
    <section v-if="role.equipment"><h2><GameMark :game="game" />装备</h2><div class="g2"><div v-for="(row, index) in role.equipment" :key="index" class="go eq"><div><p class="s">{{ row.label }}</p><h3>{{ row.name }}</h3><span class="s">{{ row.text }}</span></div><img v-if="equipmentIcons && icon(row.icon)" :src="row.icon" alt=""></div></div></section>
    <section v-if="role.tactical"><h2><GameMark :game="game" />战术道具</h2><div class="pn tac"><b>{{ role.tactical.name }}</b><span class="s">{{ role.tactical.rarity }}</span><p>{{ role.tactical.text }}</p></div></section>
    <section v-if="role.city.length"><h2><GameMark :game="game" />城区技能</h2><SkillRow :skills="role.city" /></section>
  </template>
  <footer>{{ role.time }}。{{ role.score?.credit }}<template v-if="role.guide"><br>查配队和加点，发 <b>{{ role.guide }}</b></template></footer>
</template>
