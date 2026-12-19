<script setup>
import { computed } from 'vue'
import { guideFit } from '../guide-fit.js'

const props = defineProps({
  game: String, guide: Object, roles: Array,
  source: String, version: String, checked: String, coverage: String, published: String,
  updated: Boolean, reviewed: Boolean,
})
const stale = computed(() => props.checked && Date.now() - Date.parse(props.checked.slice(0,10) + 'T00:00:00+08:00') >= 90 * 86400000)
const fit = computed(() => props.reviewed ? guideFit(props.game, props.guide, props.roles) : null)
const equipment = computed(() => props.game === 'nte' ? '弧盘' : '武器')
</script>

<template>
  <aside class="fit-box" aria-label="攻略依据与阵容匹配">
    <div class="fit-meta">
      <b>{{ coverage }}</b>
      <span>{{ version || '版本未确认' }}</span>
      <span>{{ source || '来源未标注' }}</span>
      <span>{{ checked ? '核查于 ' + checked.slice(0,10) : '核查日期未确认' }}</span>
      <span v-if="published">{{ published }}</span>
    </div>
    <p v-if="updated" class="fit-warn">有更新待核对，请优先查看原帖。以下建议基于已收录资料。</p>
    <p v-else-if="stale" class="fit-warn">距上次核查已满 90 天，请确认是否适用当前版本。</p>
    <p v-if="!fit">尚无可核对的阵容推荐，请参阅原帖。</p>
    <template v-else-if="fit.teams.length || fit.weapons.length">
      <div class="fit-grid">
        <div v-if="fit.teams.length">
          <strong>{{ fit.hasRoster ? '按队员匹配数排序' : '参考配队' }}</strong>
          <div v-for="(team,index) in fit.teams" :key="index" class="fit-row">
            <b v-if="fit.hasRoster">{{ team.matched.length }}/{{ team.names.length }}</b>
            <span v-for="name in team.names" :key="name" :class="{hit:team.matched.includes(name)}">{{ team.matched.includes(name) ? '✓ ' : '' }}{{ name }}</span>
          </div>
        </div>
        <div v-if="fit.weapons.length">
          <strong>{{ equipment }}参考</strong>
          <div class="fit-row"><span v-for="item in fit.weapons" :key="item.name" :class="{hit:item.owned}">{{ item.owned ? '✓ ' : '' }}{{ item.name }}</span></div>
        </div>
      </div>
      <p>{{ fit.hasRoster ? '✓ 表示角色快照中可见。' : '尚无角色快照，先展示公开推荐。' }}{{ fit.weapons.length ? (fit.hasWeapons ? '装备仅比对已知佩戴记录，未标记不代表未拥有。' : '暂无可比对的佩戴记录。') : '' }}</p>
    </template>
    <p v-else>暂未整理可直接匹配的阵容和装备，请查看下方资料。</p>
  </aside>
</template>

<style scoped>
.fit-box { display:grid; gap:10px; min-width:0; padding:14px 16px; margin:12px 0; background:var(--surface-soft); border-radius:var(--radius-tile); font-size:13px; line-height:1.65; overflow-wrap:anywhere; }
.fit-meta,.fit-row { display:flex; align-items:center; flex-wrap:wrap; gap:5px 10px; }
.fit-meta,.fit-box p { margin:0; color:var(--text-muted); font-size:12px; }
.fit-meta b,.fit-row b,.fit-row .hit { color:var(--game-accent,var(--accent)); }
.fit-box .fit-warn { color:var(--stale-text); }
.fit-grid { display:grid; grid-template-columns:repeat(auto-fit,minmax(min(245px,100%),1fr)); gap:14px; border-top:1px solid var(--border); padding-top:10px; }
.fit-grid strong { font-size:13px; font-weight:600; }
.fit-row { margin-top:6px; gap:5px; }
.fit-row span { border:1px solid var(--border); border-radius:var(--radius-control); background:var(--card-bg); padding:2px 7px; }
.fit-row .hit { background:var(--game-tone,var(--accent-dim)); border-color:transparent; font-weight:600; }
.fit-row b { font-variant-numeric:tabular-nums; padding-right:4px; }
</style>
