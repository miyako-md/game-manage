<script setup>
import { computed, inject } from 'vue'
import GearGrade from './GearGrade.vue'

const props = defineProps({ piece: { type: Object, required: true } })
const { images, failed } = inject('pictures')
const mark = computed(() => props.piece.mark)
const percent = row => /[%％]$/.test(row.value.trim())
function label(row) {
  if (!props.piece.echo) return row.name
  const base = /^(攻击|生命|防御)(?:力|值)?$/.exec(row.key)?.[1]
  if (!base) return row.name
  if (percent(row)) return base + '百分比'
  return /^\d+(?:\.\d+)?$/.test(row.value.trim()) ? '固定' + base : row.name
}
// The variable main stat can follow the fixed one in a returned echo.
const mains = computed(() => {
  const rows = props.piece.main.filter(r => r.name && r.value !== '未知')
  if (!props.piece.echo) return rows
  return [...rows.filter(percent), ...rows.filter(r => !percent(r))]
})
const perfect = computed(() => mark.value?.score === props.piece.limit.toFixed(2))
const replace = computed(() => mark.value?.main === 'change' && !perfect.value)
</script>
<template>
  <div class="pn training-piece" :class="{ replace }">
    <div class="piece-top">
      <img v-if="images.has(piece.icon) && !failed.has(piece.icon)" :src="piece.icon" alt="">
      <div v-else-if="piece.cells" class="cells"><p v-for="(line, i) in piece.cells" :key="i"><i v-for="(cell, j) in line" :key="j" :class="{ on: cell }"></i></p></div>
      <div class="piece-body">
        <div class="piece-title">
          <span class="place">第 {{ piece.position }} 件</span>
          <b v-if="!piece.name.endsWith('名字未知')">{{ piece.name }}</b>
          <span v-if="piece.tag" class="cost">{{ piece.tag }}</span>
        </div>
        <div v-if="mains.length" class="piece-main">
          <span>主属性</span><b>{{ label(mains[0]) }} {{ mains[0].value }}</b>
          <strong v-if="replace">建议更换</strong>
          <strong v-else-if="mark?.main === 'change'" class="alternative">非推荐</strong>
          <strong v-else-if="mark?.main === 'ok'">合适</strong>
          <span v-for="(row, i) in mains.slice(1)" :key="i">{{ label(row) }} {{ row.value }}</span>
        </div>
      </div>
      <div v-if="mark?.score != null" class="piece-value">
        <p :class="{ graded: mark.grade }">
          <span class="num">{{ mark.score }}</span> / {{ mark.limit }}
          <GearGrade :grade="mark.grade" :nte="!piece.echo" />
        </p>
        <div v-if="perfect && mark.main === 'ok'">不用换</div>
      </div>
    </div>
    <div v-if="piece.sub?.length" class="piece-rolls">
      <p v-for="(row, i) in piece.sub" :key="i" :data-tone="row.tone || undefined" :class="{ long: [...row.name].length > 7 }">
        <span>{{ label(row) }}</span><span v-if="row.value !== '未知'" class="num">{{ row.value }}</span>
      </p>
    </div>
    <p v-if="mark?.tip" class="piece-tip">{{ mark.tip }}</p>
  </div>
</template>
<style scoped>
.training-piece { margin-bottom:18px; padding:24px 32px 26px; }
.training-piece.replace { border-color:#d99566 }
.piece-top, .piece-title, .piece-main { display:flex; align-items:center; gap:20px }
.piece-top img { width:120px; height:120px; object-fit:contain }
.piece-top .cells { margin:0; display:grid; place-content:center; flex:none; min-width:108px }
.piece-body { flex:1; min-width:0 }
.piece-title, .piece-main { flex-wrap:wrap; align-items:baseline; gap:6px 17px }
.piece-title b { font-size:39px; line-height:1.3 }
.place { color:var(--t); font-weight:700; font-size:30px }
.cost, .piece-main span { color:var(--mut); font-size:28px }
.piece-main { margin-top:8px; font-size:30px }
.piece-main b { font-weight:700 }
.piece-main strong, .piece-value div { color:var(--t); font-size:29px; font-weight:700 }
.replace .piece-main strong, .piece-main strong.alternative { color:#ffb788 }
.piece-value { flex:none; text-align:right; font-size:28px; color:var(--mut) }
.piece-value .graded { display:flex; align-items:baseline; gap:8px }
.piece-value .gear-grade { align-self:center; margin-left:10px }
.piece-value .num { font-size:57px; line-height:1; color:var(--fg) }
.piece-rolls { display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:6px 62px; border-top:2px solid var(--line); margin-top:18px; padding-top:16px }
.piece-rolls p { display:flex; gap:12px; align-items:center; font-size:31px }
.piece-rolls .long { grid-column:1 / -1 }
.piece-rolls p > span:first-child { flex:1 }
.piece-rolls .num { font-size:38px; line-height:1.2 }
.piece-tip { margin-top:17px; padding-top:14px; border-top:1px solid var(--line); color:var(--fg); font-size:31px; line-height:1.45 }
.replace .piece-tip { border-color:#ffb788 }
</style>
