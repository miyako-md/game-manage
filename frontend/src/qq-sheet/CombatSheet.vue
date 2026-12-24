<script setup>
import DrawNotes from './DrawNotes.vue'
import FaceRow from './FaceRow.vue'
import GameMark from './GameMark.vue'
import MeterBar from './MeterBar.vue'
import ReportTop from './ReportTop.vue'
import StarRow from './StarRow.vue'

const props = defineProps({ snapshot: { type: Object, required: true } })
const { game, display_data: data } = props.snapshot
</script>
<template>
  <ReportTop :snapshot="snapshot" />
  <section class="lead wide"><h2><GameMark :game="game" />逆境深塔<small v-if="data.tower.text">{{ data.tower.text }}</small></h2>
    <div v-if="data.tower.missing" class="pn bare"><b>{{ data.tower.missing }}</b></div>
    <div v-for="(area, index) in data.tower.areas" v-else :key="index" class="pn tw"><header><h3>{{ area.name }}</h3><div><span class="num">{{ area.value }}</span><em>{{ area.unit }}</em></div></header>
      <div v-if="area.floors.length" class="fl"><div v-for="(floor, place) in area.floors" :key="place"><p>{{ floor.name }}<StarRow v-if="floor.stars != null" :stars="floor.stars" :cap="floor.cap" /><span v-else>{{ floor.text.replace('星数', '') }}</span></p><FaceRow v-if="floor.team.length" :game="game" :people="floor.team" /><div v-else class="s no">没有阵容</div></div></div><p v-else class="s">来源没有给出各层的明细</p>
    </div>
  </section>
  <section><h2><GameMark :game="game" />冥歌海墟<small v-if="data.sea.text">{{ data.sea.text }}</small></h2>
    <div v-if="data.sea.missing" class="pn bare"><b>{{ data.sea.missing }}</b></div>
    <template v-for="(zone, index) in data.sea.zones" v-else :key="index">
      <div v-if="zone.stages.length" class="pn tw sea"><header><h3>{{ zone.name }}</h3><span v-if="zone.text" class="s">{{ zone.text }}</span><div v-else><span class="num">{{ zone.value }}</span><em>{{ zone.unit }}</em></div></header><MeterBar :value="zone.now" :max="zone.max" />
        <div class="g2"><div v-for="(stage, place) in zone.stages" :key="place"><h4>{{ stage.name }}<span v-if="stage.rank" class="rk">{{ stage.rank }}</span></h4><div v-for="(half, side) in stage.halves" :key="side" class="hf"><div>{{ half.name }}<span v-if="half.value" class="num">{{ half.value }}</span></div><FaceRow v-if="half.team.length" :game="game" :people="half.team" /><span v-else>{{ half.text }}</span></div></div></div></div>
      <div v-else class="pn tw slim"><header><h3>{{ zone.name }}</h3><span class="s">{{ zone.text }}</span></header></div>
    </template>
  </section>
  <section><h2><GameMark :game="game" />战术全息<small v-if="data.bosses.rows.length">每个首领的最高难度</small></h2>
    <div v-if="data.bosses.missing" class="pn bare"><b>{{ data.bosses.missing }}</b></div>
    <div v-else class="stk"><div v-for="(row, index) in data.bosses.rows" :key="index" class="pn bo"><div><b>{{ row.name }}</b><span class="s">{{ row.text }}</span></div><FaceRow v-if="row.team.length" :game="game" :people="row.team" /><span v-else class="s">没有阵容</span><div class="v"><template v-if="row.value"><span class="num">{{ row.value }}</span>秒</template><template v-else>用时未知</template></div></div></div>
    <p v-if="data.bosses.more" class="s under">{{ data.bosses.more }}</p>
  </section>
  <DrawNotes :notes="data.notes" />
</template>
