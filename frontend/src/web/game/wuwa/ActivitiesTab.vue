<script setup>
import { computed, ref } from 'vue'
import { count } from '../../../wuwa-display.js'
import { Sheet, SheetContent, SheetDescription, SheetHeader, SheetTitle } from '@/components/ui/sheet'
import Block from '@/components/Block.vue'
import DataState from '@/components/DataState.vue'
import { wuwaArt } from '@/app/art.js'
import { readAt } from '@/app/format.js'
import ModeCard from '../progress/ModeCard.vue'
import FieldTree from './FieldTree.vue'
import { activitySections } from './activities.js'
import { useWuwa } from './data.js'

// The source sends no picture of its own, so each mode gets a painting of the game in turn.
const ART = ['今汐', '长离', '卡提希娅', '弗洛洛', '清宵', '安可', '维里奈', '折枝'], SHOWN = 4
const { snaps, now, id } = useWuwa()
const snapshot = computed(() => snaps.value.activities), sections = computed(() => activitySections(snapshot.value?.payload?.sections, now.value))
const cards = computed(() => sections.value.map((section, index) => ({ key: section.key, title: section.title, when: [...section.facts, section.ends].filter(Boolean).join('，'), picture: wuwaArt(ART[index % ART.length], 'scene'),
  rows: section.rows.slice(0, SHOWN).map(row => ({ name: row.label, text: [row.value, row.max].map(count).join(' / '), value: row.value, max: row.max })), text: !section.rows.length ? '来源没有给出进度数字，点开看全部内容。' : section.rows.length > SHOWN ? `还有 ${section.rows.length - SHOWN} 项，点开看全部内容。` : '' })))
const open = ref(false), key = ref(''), shown = computed(() => sections.value.find(section => section.key === key.value))
</script>
<template>
  <DataState :snapshot="snapshot" name="玩法进度" :empty="snapshot?.payload != null && !sections.length ? true : undefined" :now="now">
    <Block title="玩法" plain :note="`${readAt(snapshot.fetched_at, now)} 更新`">
      <div class="grid gap-3.5 sm:grid-cols-2 md:gap-[18px] xl:grid-cols-3" :class="cards.length > 3 && '3xl:grid-cols-4'"><ModeCard v-for="{ key: name, ...card } in cards" :key="name" v-bind="card" :game="id" low opens @open="key = name; open = true" /></div>
    </Block>
    <Sheet v-model:open="open"><SheetContent class="gap-0 data-[side=right]:w-full data-[side=right]:sm:max-w-xl"><template v-if="shown"><SheetHeader class="border-b px-5 py-4 pr-12"><SheetTitle class="title text-xl">{{ shown.title }}</SheetTitle><SheetDescription>{{ [...shown.facts, shown.ends].filter(Boolean).join('，') || '来源提供的全部内容' }}</SheetDescription></SheetHeader><div class="flex-1 overflow-y-auto overscroll-contain px-5 py-5" tabindex="0" role="region" :aria-label="shown.title"><FieldTree :data="shown.section" :exclude="['title']" /></div></template></SheetContent></Sheet>
  </DataState>
</template>
