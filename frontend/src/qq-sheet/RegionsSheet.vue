<script setup>
import DrawNotes from './DrawNotes.vue'
import FaceRow from './FaceRow.vue'
import GameMark from './GameMark.vue'
import ReportTop from './ReportTop.vue'
import { columnName } from './report-sheet.js'

const props = defineProps({ snapshot: { type: Object, required: true } })
const { game, display_data: data } = props.snapshot
</script>
<template>
  <ReportTop :snapshot="snapshot" />
  <section v-for="(row, index) in data.rows" :key="index" :class="{ lead: !index }"><h2><GameMark :game="game" />{{ row.name }}</h2>
    <div class="pn er"><header><div class="l"><template v-if="row.level"><span class="num">{{ row.level }}</span>级</template><template v-else>等级未知</template></div><div class="l">地区调度券<span class="num q">{{ row.coupon }}</span></div></header>
      <table v-if="row.areas.length && row.kinds.length" class="tb"><tbody><tr><th>还差多少</th><th v-for="kind in row.kinds" :key="kind"><template v-for="(word, place) in columnName(kind)" :key="place"><br v-if="place">{{ word }}</template></th></tr>
        <tr v-for="(area, place) in row.areas" :key="place"><td>{{ area.name }}</td><td v-for="(cell, side) in area.cells" :key="side" :class="{ un: cell === '未知', ok: cell === '收齐' }"><template v-if="cell === '未知' || cell === '收齐'">{{ cell }}</template><span v-else class="num">{{ cell }}</span></td></tr>
        <tr class="t"><td>已收集</td><td v-for="(sum, side) in row.sums" :key="side" :class="{ un: !sum.value }"><template v-if="!sum.value">未知</template><span v-else class="num">{{ sum.value }}<small>{{ sum.total }}</small></span></td></tr></tbody></table>
      <p v-else class="s none0">来源没有给出各区域的收集数量</p></div>
    <div v-if="row.bases.length" class="sm0"><div v-for="(base, place) in row.bases" :key="place" class="pn"><h4>{{ base.name }}<span>{{ base.level }}</span></h4><div class="ln" :class="{ many: base.people.length > 1 }"><FaceRow v-if="base.people.length" :game="game" :people="base.people" /><span>{{ base.who }}</span><div>{{ base.coupon ? '调度券' : '调度券未知' }}<span v-if="base.coupon" class="num" :class="{ slim: base.coupon.includes('未知') }">{{ base.coupon }}</span></div></div></div></div>
    <p v-if="row.more" class="s">{{ row.more }}</p>
  </section>
  <DrawNotes :notes="data.notes" />
</template>
