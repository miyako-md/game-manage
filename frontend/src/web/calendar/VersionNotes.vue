<script setup>
import { computed } from 'vue'
import { browserCalendarBoundary, collectVersionCalendars, formatBrowserDateTime, safeUrl } from '../../calendar.js'
import OutLink from '@/components/OutLink.vue'
/** Which notices each game's version dates and events come from. */
const props = defineProps({ games: { type: Array, required: true }, snapshots: { type: Object, required: true }, game: String, now: { type: Number, required: true } })
const boundary = (version, side) => version[side + '_at'] || version[side + '_date'] ? browserCalendarBoundary(version, side, true) : '未知'
const notes = computed(() => collectVersionCalendars(props.games, props.snapshots, props.game, props.now).filter(calendar => calendar.events.length || calendar.version.id).map(({ gameId, gameName, version, events }) => ({
  gameId, title: `${gameName}，${version.id ? `${version.id} 版本` : '已公布的活动'}`,
  text: [`版本开放 ${boundary(version, 'start')}，结束 ${boundary(version, 'end')}`, version.source_stale && '版本信息可能过期', version.coverage === 'partial' && '部分来源不可用', ...(version.diagnostics || []).map(text => text.replace('有界来源列表可能遗漏公告', '公告列表可能遗漏补充内容'))].filter(Boolean).join('。'),
  sources: [...new Map(events.map(event => [[event.source_name, event.source_title, event.source_url].join('|'), { name: event.source_name || '来源', title: event.source_title || '标题未提供', url: safeUrl(event.source_url), stale: event.stale, fetchedAt: event.fetchedAt }])).values()],
})))
</script>
<template>
  <section v-for="note in notes" :key="note.gameId" class="text-[13px]">
    <h3 class="font-medium">{{ note.title }}</h3><p class="text-muted-foreground">{{ note.text }}</p>
    <ul class="mt-1"><li v-for="source in note.sources" :key="source.name + source.title + source.url" class="text-muted-foreground py-0.5 [overflow-wrap:anywhere]">{{ source.name }}：<OutLink v-if="source.url" :href="source.url">{{ source.title }}</OutLink><template v-else>{{ source.title }}</template>{{ source.stale ? '，可能过期' : '' }}，读取于 {{ formatBrowserDateTime(source.fetchedAt) }}</li></ul>
  </section>
</template>
