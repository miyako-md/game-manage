<script setup>
import { computed, inject } from 'vue'
import { parseBeijingTime } from '../calendar.js'
import EventCell from './EventCell.vue'
import EventPicture from './EventPicture.vue'
import EventTile from './EventTile.vue'
import GameMark from './GameMark.vue'
import { AXIS_POINTS, LIMIT_DAYS, calendarContent, endText, leftText, readEvents, slashDate, sourceNotes, startText, updatedText } from './calendar-sheet.js'
import { GAMES } from './games.js'
import { choosePictures, scene } from './pictures.js'

const props = defineProps({ snapshot: { type: Object, required: true } })
const pictures = inject('pictures')
const now = parseBeijingTime(props.snapshot.as_of), { games, snapshots } = props.snapshot.display_data
const single = games.length === 1 ? games[0].game_id : ''
const events = readEvents(games, snapshots), content = calendarContent(events, now, !!single)
const { live, soon, permanent, unknown, later, far, groups } = content
const notes = sourceNotes(games, snapshots, now), updated = updatedText(games, snapshots, id => GAMES[id].name)
const undated = single ? [...permanent, ...unknown] : []
const listed = [...groups.flatMap(group => [...group.large, ...group.small]), ...soon, ...undated]
// Only what carries 约 in this picture: a start that has passed is not shown.
const estimated = live.some(event => event.estimatedEnd) || soon.some(event => event.estimatedStart)
const readable = games.some(({ game_id: id }) => Array.isArray(snapshots[id]?.events?.payload))
const summary = !readable ? '没有活动数据' : single ? `${live.length} 个进行中，${soon.length} 个即将开始` : `${LIMIT_DAYS} 天内有 ${live.length} 个截止，${soon.length} 个开始`

const HEAD = { wuthering_waves: ['wuwa-scene-anna', ''], nte: ['nte-card-nx', '50% 12%'], endfield: ['scene-endfield-steel', '50% 20%'] }
// Left edge, width and outline of the slanted pictures, for three games and for two.
const SLABS = {
  3: [[0, 430, '0 0,100% 0,78% 100%,0 100%'], [324, 436, '24% 0,100% 0,76% 100%,0 100%'], [650, 430, '24% 0,100% 0,100% 100%,0 100%']],
  2: [[0, 594, '0 0,100% 0,82.6% 100%,0 100%'], [486, 594, '17.4% 0,100% 0,100% 100%,0 100%']],
  1: [[0, 1080, '0 0,100% 0,100% 100%,0 100%']],
}
const heads = computed(() => games.map(({ game_id: id }, index) => {
  const [left, width, outline] = SLABS[games.length][index], [name, position] = HEAD[id]
  return { id, src: single ? scene(pictures, GAMES[id].scene, name) : scene(pictures, name, GAMES[id].scene), place: { left: `${left}px`, width: `${width}px`, clipPath: `polygon(${outline})` }, position: single ? '50% 30%' : position }
}))
const chosen = computed(() => choosePictures(listed, pictures, heads.value.map(head => head.src.replace('/art/', '/art/event/'))))
const withTime = event => [event.category, endText(event)].filter(Boolean).join('，')
const leftOut = [later && `${later} 个|还有 ${LIMIT_DAYS} 天以上才截止`, far && `${far} 个|还有 ${LIMIT_DAYS} 天以上才开始`].filter(Boolean).map(text => [text.split('|')])
const rest = [permanent.length && [`${permanent.length} 个`, '长期开放'], unknown.length && [`${unknown.length} 个`, '时间未公布']].filter(Boolean)
if (rest.length) leftOut.push(rest)
</script>
<template>
  <div class="cal">
    <div v-for="head in heads" :key="head.id" class="sl" :class="GAMES[head.id].style" :style="head.place"><img v-if="head.src" :src="head.src" :alt="GAMES[head.id].name" :style="head.position ? { objectPosition: head.position } : null"></div>
    <div class="tt"><h1>{{ single ? `${GAMES[single].name}日历` : '活动日历' }}</h1><p>{{ summary }}</p></div>
  </div>
  <section class="first">
    <div v-if="notes.length" class="note"><p v-for="note in notes" :key="note.gameId" :class="GAMES[note.gameId].style"><GameMark :game="note.gameId" /><b>{{ GAMES[note.gameId].name }}</b><span>{{ note.text }}</span></p></div>
    <div v-if="groups.length" class="ax">
      <div class="a"><span class="num">{{ slashDate(now) }}</span><i></i>今天</div>
      <div v-for="group in groups.slice(0, AXIS_POINTS - 1)" :key="group.day"><span class="num">{{ group.date }}</span><i :style="{ transform: `scale(${1 + Math.min(group.count, 13) / 16})` }"></i>{{ group.count }} 个</div>
    </div>
    <div v-if="!single && listed.length" class="leg"><span v-for="{ game_id: id } in games" :key="id" :class="GAMES[id].style"><GameMark :game="id" />{{ GAMES[id].name }}</span></div>
    <div v-for="group in groups" :key="group.day" class="dg">
      <div class="dh"><div class="num">{{ group.date }}</div><b>{{ leftText(group.left) }}</b><span>{{ group.count }} 个截止</span></div>
      <div v-if="group.large.length" class="big" :class="group.large.length % 3 === 0 ? 'g3' : 'g2'"><EventTile v-for="event in group.large" :key="event.id" :event="event" :src="chosen[event.id]" :text="withTime(event)" :tag="!single" /></div>
      <div v-if="group.small.length" :class="group.small.length === 1 ? 'lst' : 'c2'"><EventCell v-for="event in group.small" :key="event.id" :event="event" :src="chosen[event.id]" :text="withTime(event)" :tag="!single" /></div>
    </div>
  </section>
  <section v-if="soon.length">
    <h2><GameMark :game="single" />即将开始</h2>
    <div class="lst">
      <div v-for="event in soon" :key="event.id" class="row" :class="GAMES[event.gameId].style">
        <EventPicture :src="chosen[event.id]" :name="event.name" />
        <div><b>{{ event.name }}</b><span>{{ single ? '' : `${GAMES[event.gameId].name}，` }}{{ event.category }}</span></div><em>{{ startText(event, now) }}</em>
      </div>
    </div>
  </section>
  <section v-if="undated.length">
    <h2><GameMark :game="single" />长期开放和时间未定</h2>
    <div class="c2"><EventCell v-for="event in undated" :key="event.id" :event="event" :src="chosen[event.id]" :text="event.permanent ? '长期开放' : '时间未定'" /></div>
  </section>
  <section v-if="!single && leftOut.length">
    <h2><GameMark />没有列出的</h2>
    <div class="rest"><p v-for="line in leftOut" :key="line[0][0] + line[0][1]"><template v-for="([count, text], index) in line" :key="text">{{ index ? '，' : '' }}<b>{{ count }}</b>{{ text }}</template></p></div>
  </section>
  <footer>
    时间为北京时间。{{ estimated ? '标“约”的时间官方未公布，按版本更新推算。' : '' }}<br>{{ updated ? `活动更新于 ${updated}。` : '' }}<template v-if="single">看三款游戏的活动，发 <b>日历</b></template><template v-else>看一款游戏的全部活动，发 <b>{{ GAMES[games[0].game_id].name }} 日历</b></template>
  </footer>
</template>
