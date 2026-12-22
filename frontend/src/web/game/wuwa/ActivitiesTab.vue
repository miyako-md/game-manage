<script setup>
import { computed, ref } from 'vue'
import { count } from '../../../wuwa-display.js'
import { Button } from '@/components/ui/button'
import { Sheet, SheetContent, SheetDescription, SheetHeader, SheetTitle } from '@/components/ui/sheet'
import Block from '@/components/Block.vue'
import DataState from '@/components/DataState.vue'
import Meter from '@/components/Meter.vue'
import { readAt } from '@/app/format.js'
import FieldTree from './FieldTree.vue'
import { activitySections } from './activities.js'
import { useWuwa } from './data.js'

const { snaps, now, id } = useWuwa()
const snapshot = computed(() => snaps.value.activities), sections = computed(() => activitySections(snapshot.value?.payload?.sections, now.value))
const open = ref(false), key = ref(''), shown = computed(() => sections.value.find(section => section.key === key.value))
</script>
<template>
  <DataState :snapshot="snapshot" name="玩法进度" :empty="snapshot?.payload != null && !sections.length ? true : undefined" :now="now">
    <div class="grid items-start gap-x-10 gap-y-8 lg:grid-cols-2">
      <Block v-for="section in sections" :key="section.key" :title="section.title" :note="[...section.facts, section.ends].filter(Boolean).join('，')">
        <template #actions><Button size="sm" variant="outline" :aria-label="`${section.title}的详情`" @click="key = section.key; open = true">详情</Button></template>
        <ul v-if="section.rows.length"><li v-for="row in section.rows" :key="row.key" class="grid grid-cols-[minmax(0,7rem)_minmax(0,1fr)_minmax(4.5rem,auto)] items-center gap-4 border-b py-2"><span class="[overflow-wrap:anywhere]">{{ row.label }}</span><Meter :value="row.value" :max="row.max" :game="id" :label="`${section.title}的${row.label}`" /><span class="text-right"><b :class="row.value == null ? 'text-muted-foreground font-normal' : 'font-semibold'">{{ count(row.value) }}</b><span class="text-muted-foreground"> / {{ count(row.max) }}</span></span></li></ul>
        <p v-else class="text-muted-foreground border-b py-2">这个玩法没有进度数字，请看详情。</p>
      </Block>
    </div>
    <p class="text-muted-foreground mt-6 text-[13px]">读取于 {{ readAt(snapshot.fetched_at, now) }}。栏目和名称由来源决定。</p>
    <Sheet v-model:open="open"><SheetContent class="gap-0 data-[side=right]:w-full data-[side=right]:sm:max-w-xl"><template v-if="shown"><SheetHeader class="border-b px-5 py-4 pr-12"><SheetTitle class="text-xl">{{ shown.title }}</SheetTitle><SheetDescription>{{ [...shown.facts, shown.ends].filter(Boolean).join('，') || '来源提供的全部内容' }}</SheetDescription></SheetHeader><div class="flex-1 overflow-y-auto overscroll-contain px-5 py-5" tabindex="0" role="region" :aria-label="shown.title"><FieldTree :data="shown.section" :exclude="['title']" /></div></template></SheetContent></Sheet>
  </DataState>
</template>
