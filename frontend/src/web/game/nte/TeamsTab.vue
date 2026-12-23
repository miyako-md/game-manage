<script setup>
import { computed, ref, shallowRef } from 'vue'
import { safeUrl } from '../../../calendar.js'
import { Input } from '@/components/ui/input'
import { Sheet, SheetContent, SheetDescription, SheetHeader, SheetTitle } from '@/components/ui/sheet'
import Block from '@/components/Block.vue'
import OutLink from '@/components/OutLink.vue'
import Picture from '@/components/Picture.vue'
import { nteArt, nteNamed } from '@/app/art.js'
import { useGame } from '../use-game.js'
import Part from './Part.vue'
import Thumb from './Thumb.vue'
import { filterEntries, list } from './model.js'

const { snapshots } = useGame()
const entries = computed(() => list(snapshots.value.teams?.payload?.entries))
const search = ref(''), rows = computed(() => filterEntries(entries.value, { search: search.value }))
const opened = ref(false), team = shallowRef(null)
function open(entry) { team.value = entry; opened.value = true }
const title = entry => entry.name || '未命名配队', pictures = entry => (Array.isArray(entry.image_urls) ? entry.image_urls : []).map(safeUrl).filter(Boolean)
</script>
<template>
  <Block title="官方配队" note="塔吉多的官方推荐，公共内容">
    <Part cap="teams" name="官方配队" :empty="payload => !list(payload.entries).length" empty-text="目前没有官方配队推荐">
      <div class="flex flex-wrap items-center gap-2 pb-3"><Input v-model="search" type="search" class="w-full sm:w-60" aria-label="搜索配队" placeholder="名称或说明" autocomplete="off" /><span class="text-muted-foreground ml-auto text-[13px]" role="status">显示 {{ rows.length }} / {{ entries.length }} 项</span></div>
      <p v-if="!rows.length" class="text-muted-foreground border-y py-8 text-center">没有符合搜索的配队。</p>
      <ul v-else class="grid gap-3 md:grid-cols-2 md:gap-4"><li v-for="(entry, index) in rows" :key="`${entry.id}-${index}`" class="flex"><button type="button" class="bg-background hover:border-(--line) group/team focus-visible:ring-ring/50 flex w-full items-stretch overflow-hidden rounded-lg border text-left outline-none focus-visible:ring-3" @click="open(entry)"><Thumb :candidates="[...nteNamed(entry.name).map(name => nteArt(name)), entry.icon_url]" :name="title(entry)" class="h-auto min-h-40 w-32 rounded-none text-3xl md:min-h-52 md:w-44" /><span class="min-w-0 flex-1 px-4 py-3.5"><span class="title mb-1 block text-lg [overflow-wrap:anywhere]">{{ title(entry) }}</span><span class="text-muted-foreground line-clamp-2 max-w-prose [overflow-wrap:anywhere]">{{ entry.description || '没有提供说明' }}</span></span><span class="text-muted-foreground shrink-0 py-4 pr-4 text-[13px]">{{ pictures(entry).length ? `${pictures(entry).length} 张图` : '没有图片' }}</span></button></li></ul>
    </Part>
    <Sheet v-model:open="opened">
      <SheetContent class="gap-0 data-[side=right]:w-full data-[side=right]:sm:max-w-2xl">
        <template v-if="team">
          <SheetHeader class="border-b px-5 py-4 pr-12"><SheetTitle class="text-xl leading-snug [overflow-wrap:anywhere]">{{ title(team) }}</SheetTitle><SheetDescription>塔吉多官方配队推荐</SheetDescription></SheetHeader>
          <div class="flex flex-1 flex-col gap-5 overflow-y-auto overscroll-contain px-5 py-5" tabindex="0" role="region" aria-label="配队说明">
            <p class="max-w-prose text-base leading-relaxed whitespace-pre-wrap [overflow-wrap:anywhere]" :class="!team.description && 'text-muted-foreground'">{{ team.description || '来源没有提供说明。' }}</p>
            <figure v-for="(url, index) in pictures(team)" :key="index"><Picture :candidates="[url]" :alt="`${title(team)}，图片 ${index + 1}`" class="h-auto max-w-full rounded-md"><p class="text-muted-foreground border-y py-4">图片暂时打不开。</p></Picture><figcaption class="mt-1.5 text-[13px]"><OutLink :href="url">打开原图 {{ index + 1 }}</OutLink></figcaption></figure>
          </div>
        </template>
      </SheetContent>
    </Sheet>
  </Block>
</template>
