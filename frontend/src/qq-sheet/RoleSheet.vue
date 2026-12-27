<script setup>
import { computed, inject } from 'vue'
import { parseBeijingTime } from '../calendar.js'
import BigStats from './BigStats.vue'
import GameMark from './GameMark.vue'
import PieceRow from './PieceRow.vue'
import RoleHero from './RoleHero.vue'
import TrainingHead from './TrainingHead.vue'
import WeightedPiece from './WeightedPiece.vue'
import SkillRow from './SkillRow.vue'
import { readRole } from './role-sheet.js'

const props = defineProps({ snapshot: { type: Object, required: true } })
const { game, display_data: data } = props.snapshot, role = readRole(props.snapshot, parseBeijingTime(props.snapshot.as_of))
const plan = data.role_progress?.picture
// A training-only play shows the worn items without importing a different model's scores.
const weighted = !!plan
const hasTones = role.pieces?.some(p => p.sub?.some(row => row.tone))
const pictures = inject('pictures'), icon = src => src && pictures.images.has(src) && !pictures.failed.has(src) ? src : ''
const equipmentIcons = computed(() => role.equipment?.some(row => icon(row.icon)))
</script>
<template>
  <TrainingHead v-if="plan" :role="role" :picture="plan" :skill-notes="data.role_progress.skill_notes" :art="data.art" :fallback="data.fallback_url" />
  <RoleHero v-else :role="role" :art="data.art" :fallback="data.fallback_url" />
  <section v-if="role.bare && !plan" class="next"><div class="pn bare"><b>只有基础信息</b><p>{{ { wuthering_waves: '属性、武器、技能和声骸还没有读到。在网站上打开这名角色，读到以后再查。', nte: '属性、弧盘、战技和卡带还没有读到。', endfield: '武器、技能和装备还没有读到。' }[game] }}</p></div></section>
  <template v-else>
    <section v-if="game !== 'endfield' && (!plan || role.big.length || role.rest.length)" class="next"><BigStats v-if="role.big.length || role.rest.length" :big="role.big" :rest="role.rest" :zeros="role.zeros" /><div v-else class="pn s">没有属性数据</div></section>
    <section v-if="!plan || role.gear || role.skills.length || role.gem" :class="{ next: game === 'endfield' }">
      <h2><GameMark :game="game" />{{ role.gearTitle }}</h2>
      <div v-if="role.gear" class="pn wp"><img v-if="icon(role.gear.icon)" :src="role.gear.icon" alt=""><div><b>{{ role.gear.name }}</b><p>{{ role.gear.text }}</p><p v-if="role.gear.stats.length"><span v-for="(row, index) in role.gear.stats" :key="index" class="st1">{{ row.name }}<span class="num">{{ row.value }}</span></span></p></div></div>
      <div v-else-if="!plan" class="pn s">{{ role.noGear }}</div>
      <div v-if="role.gem" class="pn gem"><b>{{ role.gem.name }}</b><p v-for="(term, index) in role.gem.terms" :key="index">{{ term.name }}<span v-if="term.value" class="num">{{ term.value }}</span><span v-else-if="!plan" class="s">等级未知</span></p></div>
      <SkillRow v-if="role.skills.length" :skills="role.skills" /><div v-else-if="!plan" class="pn s gap">没有技能数据</div>
      <p v-if="role.mastery" class="s under">{{ role.mastery }}</p>
    </section>
    <section v-if="role.pieces && (!plan || role.pieces.length)" :class="{ 'weighted-gear': weighted }">
      <h2><GameMark :game="game" />{{ role.piecesTitle }}<small v-if="!weighted && role.score.marked">白字为有效词条</small></h2>
      <template v-if="weighted">
        <div v-if="hasTones" class="legend">
          <b>{{ game === 'nte' ? '词条潜力' : '有效词条' }}</b>
          <span data-tone="high">高权重</span><span data-tone="low">低权重</span><span data-tone="none">不计分</span>
        </div>
        <WeightedPiece v-for="piece in role.pieces" :key="piece.id" :piece="piece" />
      </template>
      <template v-else>
        <PieceRow v-for="piece in role.pieces" :key="piece.id" :piece="piece" /><div v-if="!role.pieces.length" class="pn s" :class="{ low: role.set }">{{ role.noPieces }}</div>
      </template>
      <div v-if="role.set" class="pn set"><img v-if="icon(role.set.icon)" :src="role.set.icon" alt=""><div>{{ role.set.text }}<template v-if="role.set.note"><br><span class="s">{{ role.set.note }}</span></template></div></div>
    </section>
    <section v-if="role.equipment && (!plan || role.equipment.length)"><h2><GameMark :game="game" />装备</h2><div class="g2"><div v-for="(row, index) in role.equipment" :key="index" class="go eq"><div><p class="s">{{ row.label }}</p><h3>{{ row.name }}</h3><span class="s">{{ row.text }}</span></div><img v-if="equipmentIcons && icon(row.icon)" :src="row.icon" alt=""></div></div></section>
    <section v-if="role.tactical"><h2><GameMark :game="game" />战术道具</h2><div class="pn tac"><b>{{ role.tactical.name }}</b><span class="s">{{ role.tactical.rarity }}</span><p>{{ role.tactical.text }}</p></div></section>
    <section v-if="role.city.length"><h2><GameMark :game="game" />城区技能</h2><SkillRow :skills="role.city" /></section>
  </template>
  <footer>
    {{ role.time }}<template v-if="plan">　游戏管家评分（非官方）</template><template v-else>。</template>{{ weighted ? '' : role.score?.credit }}
    <template v-if="role.guide"><br>{{ plan ? '攻略指令' : '查配队和加点，发' }} <b>{{ role.guide }}</b></template>
  </footer>
</template>
<style scoped>
.training-head ~ section { margin-top:54px }
.weighted-gear .legend { display:flex; gap:48px; align-items:center; margin:-4px 0 24px; font-size:31px }
.legend span { display:inline-flex; gap:12px; align-items:center }
.weighted-gear :deep([data-tone])::before { content:""; display:block; flex:0 0 27px; height:27px; background:currentColor }
.weighted-gear :deep([data-tone="high"]) { color:#ffda7a; font-weight:700 }
.weighted-gear :deep([data-tone="high"])::before { clip-path:polygon(50% 0,64% 32%,100% 38%,74% 63%,80% 100%,50% 82%,20% 100%,26% 63%,0 38%,36% 32%) }
.weighted-gear :deep([data-tone="low"]) { color:#85d9ff }
.weighted-gear :deep([data-tone="low"])::before { clip-path:polygon(50% 9%,91% 50%,50% 91%,9% 50%) }
.weighted-gear :deep([data-tone="none"]) { color:var(--mut) }
.weighted-gear :deep([data-tone="none"])::before { clip-path:inset(42% 10%) }
</style>
