<script setup>
import { inject } from 'vue'
import DrawNotes from './DrawNotes.vue'
import GameMark from './GameMark.vue'
import MeterBar from './MeterBar.vue'
import ReportTop from './ReportTop.vue'
import { firstPicture } from './pictures.js'

const props = defineProps({ snapshot: { type: Object, required: true } }), pictures = inject('pictures')
const { game, display_data: data } = props.snapshot
const picture = row => row.portrait || row.icon ? firstPicture(pictures, row.portrait, row.icon) : ''
</script>
<template>
  <ReportTop :snapshot="snapshot" />
  <section class="lead wide"><h2><GameMark :game="game" />驻守干员<small>数字是心情</small></h2>
    <div v-for="(room, index) in data.rooms" :key="index" class="rm"><header><h3>{{ room.name }}</h3><span class="s"><template v-if="room.level"><span class="num">{{ room.level }}</span>级</template><template v-else>等级未知</template></span></header>
      <div class="op"><div v-for="(row, place) in room.people" :key="place" :class="{ low: row.low }"><img v-if="picture(row)" :src="picture(row)" :alt="row.name"><div v-else class="none"><span>{{ [...row.name][0] }}</span></div><div class="bd"><h4 :class="{ long: [...row.name].length > 4 }">{{ row.name }}<span v-if="row.value" class="num">{{ row.value }}</span><span v-else class="q">心情未知</span></h4><MeterBar :value="row.now" :max="100" /><p>{{ row.text }}</p></div></div></div></div>
    <div v-if="data.empty.length" class="pn emp"><p v-for="(row, index) in data.empty" :key="index"><b>{{ row.name }}</b><span>{{ row.text }}</span></p></div>
    <p v-if="data.more" class="s after">{{ data.more }}</p>
  </section>
  <DrawNotes :notes="data.notes" />
</template>
