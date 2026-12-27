<script setup>
import { computed } from 'vue'
import { nteBadges } from '../assessment-display.js'
import { displayNteText } from '../nte-display.js'
import { nteNamedIcon } from '../nte-icons.js'
import NteIcon from './NteIcon.vue'
// assessment: the score of these pieces (the one RoleAssessment read).
const props = defineProps({ role:{type:Object,required:true}, assessment:{type:Object,default:null}, reviewed:Map })
const badges = computed(() => props.reviewed ?? nteBadges(props.assessment, props.role?.suit))
const symbol = (item, key, index) => key === 'properties' ? ({ high: '★ ', low: '◆ ' })[props.reviewed?.get(item)?.tones[index]] : ''
const show = value => value == null || value === '' ? '未提供' : typeof value === 'object' ? JSON.stringify(value) : String(value)
const rows = value => Array.isArray(value) ? value : []
// The source has no awakening name field: keep a short leading title when the
// text carries one, otherwise number the awakening; never show its effect text.
const awakenName = (effect, i) => { const title = displayNteText(effect).split(/[\n：:]/)[0].trim(); return !title || title.length > 12 || title.endsWith('待核验') ? `觉醒 ${i + 1}` : title }
// The upstream groups are only `core` and `pie`; the game calls them 卡带 and 驱动 (空幕 is the whole board).
const GROUPS = [{ key:'core', label:'卡带' }, { key:'pie', label:'驱动' }]
// Real piece counts are unverified (the samples used 4 + 2): any count fills the grid in order,
// a group without pieces has no heading, and malformed entries are skipped rather than shown.
const parts = (suit, key) => rows(suit?.[key]).filter(item => item && typeof item === 'object')
const pieces = suit => GROUPS.reduce((n, g) => n + parts(suit, g.key).length, 0)
</script>
<template>
  <div class="nte-equipped-details">
    <section><h4>觉醒</h4><p v-if="rows(role.awaken_effects).length">{{ rows(role.awaken_effects).map(awakenName).join(' · ') }}</p><p v-else>未提供</p></section>
    <section v-if="role.weapon"><h4>弧盘资料</h4><p>{{ show(role.weapon.name) }} · 突破 {{ show(role.weapon.breakthrough_level) }}</p><dl><div v-for="(p,i) in rows(role.weapon.properties)" :key="i"><dt>{{ show(p.name) }}</dt><dd>{{ show(p.value) }}</dd></div></dl></section>
    <section class="equipped-suit"><h4>已装备套装</h4>
      <template v-if="role.suit">
        <header class="nte-suit-head"><NteIcon :src="nteNamedIcon('sets', role.suit.name)" :name="show(role.suit.name)" size="large" /><div><strong>{{ show(role.suit.name) }}</strong><span class="nte-suit-count">激活数 <b>{{ show(role.suit.activation_count) }}</b></span></div></header>
        <template v-for="group in GROUPS" :key="group.key"><div v-if="parts(role.suit, group.key).length" class="nte-drive-group"><h5 class="nte-drive-group-title">{{ group.label }}<span>{{ parts(role.suit, group.key).length }} 件</span></h5>
          <div class="nte-drives"><article v-for="(item,i) in parts(role.suit, group.key)" :key="i" class="nte-drive">
            <h6 class="nte-drive-name">{{ show(item.name) }} · Lv{{ show(item.level) }}</h6>
            <p v-if="reviewed?.get(item)?.advice">{{ reviewed.get(item).advice }}</p>
            <template v-for="kind in [{ key:'main_properties', label:'主属性' }, { key:'properties', label:'副属性' }]" :key="kind.key"><p class="nte-drive-kind">{{ kind.label }}</p><dl v-if="rows(item[kind.key]).length"><div v-for="(p,j) in rows(item[kind.key])" :key="j"><dt>{{ symbol(item, kind.key, j) }}{{ show(p?.name) }}</dt><dd>{{ show(p?.value) }}</dd></div></dl><p v-else class="nte-drive-empty">未提供</p></template>
            <!-- An unscorable piece has no badge; the set's reason is in the assessment block. -->
            <p v-if="badges.get(item)?.value != null" class="nte-drive-score" :aria-label="`单件评分 ${badges.get(item).value} / ${badges.get(item).max}${badges.get(item).grade ? ' 等级 ' + badges.get(item).grade : ''}`">
              <b>{{ badges.get(item).value }}</b><small>/ {{ badges.get(item).max }}</small><span v-if="badges.get(item).grade">{{ badges.get(item).grade }}</span>
            </p>
          </article></div></div></template>
        <p v-if="!pieces(role.suit)">驱动件 未提供</p>
      </template><p v-else>未提供</p></section>
  </div>
</template>
<style scoped>
.nte-equipped-details{display:grid;gap:10px;font-size:13px;line-height:1.6;overflow-wrap:anywhere}
/* Each block is a soft tile with a hairline inside the role's white card. */
.nte-equipped-details>section{margin:0;padding:12px 14px;border-radius:var(--radius-well);background:var(--surface-soft);box-shadow:inset 0 0 0 1px var(--overlay-2)}
.nte-equipped-details h4,.nte-equipped-details h5{margin:0 0 4px;color:var(--text-muted);font-size:12px;font-weight:500}
.nte-equipped-details p{margin:4px 0;white-space:pre-wrap}
.nte-equipped-details dl>div{display:flex;justify-content:space-between;gap:12px}
.nte-equipped-details dd{margin:0}
/* Set header: its icon, name and active count, like an echo set line. */
.nte-suit-head{display:flex;align-items:center;gap:12px;margin:6px 0 4px}
.nte-suit-head>div{display:grid;min-width:0}
.nte-suit-head strong{color:var(--text);font-size:15px;font-weight:600;line-height:22px}
.nte-suit-count{color:var(--text-muted);font-size:12px}
.nte-suit-count b{color:var(--text);font-weight:600}
/* One cell per piece, grouped 卡带 / 驱动; the grid follows .wuwa-echoes. */
.nte-drive-group{margin-top:10px}
.nte-drive-group-title{display:flex;align-items:baseline;gap:8px}
.nte-drive-group-title span{font-size:12px;font-variant-numeric:tabular-nums}
.nte-drives{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,240px),1fr));gap:10px}
.nte-drive{min-width:0;padding:12px 14px;border-radius:var(--radius-well);background:var(--card-bg);box-shadow:inset 0 0 0 1px var(--overlay-2)}
.nte-drive-name{margin:0 0 4px;color:var(--text);font-size:14px;font-weight:600;line-height:20px}
.nte-drive-kind{margin:6px 0 0!important;color:var(--text-muted);font-size:12px}
.nte-drive dl{margin:0}
.nte-drive dl>div{padding:2px 0;border-bottom:1px solid var(--border)}
.nte-drive dt{color:var(--text-muted)}
.nte-drive dd{color:var(--text);font-weight:500;font-variant-numeric:tabular-nums}
.nte-drive-empty{color:var(--text-muted)}
/* Piece score: value / maximum and the grade chip, like the WuWa echo badge. */
.nte-drive-score{display:flex;align-items:baseline;gap:6px;margin:8px 0 0!important;font-variant-numeric:tabular-nums}
.nte-drive-score b{color:var(--text);font-size:15px;font-weight:600}
.nte-drive-score small{color:var(--text-muted);font-size:12px}
.nte-drive-score span{margin-left:auto;padding:0 8px;border-radius:var(--radius-chip);background:var(--game-nte-tone);color:var(--game-nte);font-size:12px;font-weight:600;line-height:20px}
</style>
