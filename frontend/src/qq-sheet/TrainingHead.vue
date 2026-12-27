<script setup>
import { computed, inject } from 'vue'
import GearGrade from './GearGrade.vue'
import GameMark from './GameMark.vue'
import { GAMES } from './games.js'
import { heroPicture } from './portrait.js'

const props = defineProps({
  role: { type: Object, required: true }, picture: { type: Object, required: true },
  skillNotes: { type: Array, default: () => [] },
  art: { type: String, default: '' }, fallback: { type: String, default: null },
})
const pictures = inject('pictures')
const letters = computed(() => [...props.role.name].length)
const portrait = computed(() => heroPicture(pictures, props.role.game, props.art, props.fallback, letters.value))
const nameSize = computed(() => Math.max(62, Math.min(144, Math.floor(462 / Math.max(1, letters.value)))))
const training = computed(() => props.picture.score != null || props.picture.summary || props.picture.required.length || props.picture.optional.length || props.skillNotes.length)
const achievement = computed(() => ['已达推荐', '已练满'].includes(props.picture.state) ? props.picture.state : '')
const gearTitle = computed(() => ({ wuthering_waves: '声骸', nte: '空幕', endfield: '装备' })[props.role.game])
// The same metric also stands on its own in a text reply.
const metric = computed(() => {
  const { gear } = props.picture
  return gear.startsWith(gearTitle.value) ? gear.slice(gearTitle.value.length).trimStart() : gear
})
// Split the complete, server-formatted score for typography. Leave subtotals intact.
const gearTotal = computed(() => {
  const parts = /^(声骸品质|空幕词条潜力) (\d{1,3}\.\d{2}) \/ (250|300)(?:（([A-Z]{1,3})）)?$/.exec(props.picture.gear)
  if (!parts) return null
  const [, label, value, limit, grade] = parts
  const echo = props.role.game === 'wuthering_waves' && label === '声骸品质' && limit === '250'
  const board = props.role.game === 'nte' && label === '空幕词条潜力' && limit === '300'
  if (!(echo || board) || Number(value) > Number(limit)) return null
  return { title: echo ? '声骸总分' : label, value, limit, grade }
})
const tasks = computed(() => [
  ['优先', props.picture.required],
  ['技能', props.skillNotes],
  ['可选', props.picture.optional],
].filter(([, lines]) => lines.length))
</script>
<template>
  <div class="training-head">
    <div class="rh" :class="[GAMES[role.game].style, 'is-' + portrait.kind]">
      <div class="sl">
        <img v-if="portrait.smoke" class="sm" :src="portrait.smoke" alt="">
        <img v-if="portrait.ground" class="bgs" :src="portrait.ground" alt="" :style="{ objectPosition: portrait.at }">
        <img v-if="portrait.src" class="ch" :src="portrait.src" :alt="role.name" :style="portrait.style">
      </div>
      <header>
        <h1 :style="{ fontSize: nameSize + 'px' }">{{ role.name }}</h1>
        <p v-if="role.level != null || role.facts.length" class="profile"><b v-if="role.level != null">{{ role.level }} 级</b><span v-if="role.facts.length">{{ role.facts.join('，') }}</span></p>
        <p v-if="role.pips.text" class="copies">{{ role.pips.text }}</p>
        <p class="route"><GameMark :game="role.game" />{{ training ? '当前练度' : '配装建议' }}<span v-if="picture.play">{{ picture.play }}</span></p>
        <p v-if="picture.score != null" class="score"><span class="num" :class="{ wide: picture.score.length > 5 }">{{ picture.score }}</span> / 100</p>
        <p v-else-if="picture.summary" class="subtotal">{{ picture.summary }}</p>
      </header>
      <p v-if="achievement || (picture.score != null && picture.summary)" class="target">
        <strong v-if="achievement">{{ achievement }}</strong><span v-if="picture.score != null && picture.summary">{{ picture.summary }}</span>
      </p>
    </div>
    <div class="training-body">
      <div v-for="[label, lines] in tasks" :key="label" class="task">
        <h3>{{ label }}</h3>
        <div><p v-for="(line, i) in lines" :key="i">{{ line }}</p></div>
      </div>
      <div v-if="picture.gear || picture.equipment.length" class="loadout">
        <h3 v-if="gearTotal" class="gear-total">{{ gearTotal.title }}<span>
          <strong class="num">{{ gearTotal.value }}</strong> / {{ gearTotal.limit }}
          <GearGrade :grade="gearTotal.grade" :nte="role.game === 'nte'" />
        </span></h3>
        <h3 v-else>{{ gearTitle }}<span v-if="metric">{{ metric }}</span></h3>
        <p v-for="(line, i) in picture.equipment" :key="i">{{ line }}</p>
      </div>
    </div>
  </div>
</template>
<style scoped>
.training-head .rh { height:auto; min-height:650px; display:flex; flex-direction:column; justify-content:space-between }
.training-head .rh::before { content:""; position:absolute; inset:0; z-index:1; background:linear-gradient(90deg,var(--bg),color-mix(in srgb,var(--bg) 75%,transparent) 31%,transparent 61%) }
.training-head .rh::after { height:305px; background:linear-gradient(transparent,var(--bg) 92%) }
.training-head .rh.nte.is-poster .ch { transform:translateX(130px) }
.training-head header { position:relative; z-index:2; width:548px; padding:54px 0 20px 48px }
.training-head h1 { line-height:1.12; margin:0 0 26px }
.profile,.copies { font-size:33px; line-height:1.5; font-weight:700 }
.profile span { font-weight:400 }
.profile b+span { margin-left:25px }
.copies { color:var(--mut); font-weight:400 }
.route { display:flex; align-items:center; gap:14px; margin:36px 0 12px; color:var(--t); font-weight:700; font-size:35px }
.route span { font-size:31px; padding-left:18px; margin-left:5px; border-left:1px solid var(--mut); color:var(--fg); max-width:264px }
.score { display:flex; gap:18px; align-items:baseline; color:var(--mut); font-size:45px; font-weight:700; line-height:1.1; white-space:nowrap }
.score .num { font-size:142px; font-weight:700; color:var(--fg) }
.score .num.wide { font-size:123px }
.subtotal { font-size:50px; font-weight:700; margin-top:18px }
.target { position:relative; z-index:2; margin:0 48px; display:flex; gap:26px; align-items:baseline; font-size:36px; padding-bottom:27px }
.target strong { flex:none; font-size:44px; font-weight:900; color:var(--t) }
.training-body { margin:0 48px }
.task { padding:26px 0; border-top:2px solid var(--line); display:grid; grid-template-columns:95px 1fr; gap:28px; font-size:37px; line-height:1.5 }
.task h3 { font-size:35px; color:var(--t); font-weight:700 }
.task p+p,.loadout p+p { margin-top:9px }
.loadout { margin-top:10px; padding:26px 32px 30px; background:var(--card); border:2px solid var(--edge); border-radius:var(--r) }
.loadout h3 { display:flex; align-items:baseline; justify-content:space-between; gap:18px; color:var(--t); font-size:40px }
.loadout h3 span { font-size:31px; font-weight:400; color:var(--fg) }
.loadout .gear-total { align-items:center; font-size:44px; color:var(--fg) }
.loadout .gear-total span { display:flex; align-items:baseline; gap:16px; white-space:nowrap; font-size:40px; font-weight:700; color:var(--mut) }
.gear-total .num { color:var(--t); font-size:96px; font-weight:700; line-height:1 }
.gear-total .gear-grade { align-self:center; font-size:58px; margin-left:12px }
.loadout h3+p { margin-top:14px }
.loadout .gear-total+p { margin-top:22px; border-top:2px solid var(--line); padding-top:20px }
.loadout p { font-size:35px; line-height:1.5 }
</style>
