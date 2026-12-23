<script setup>
import { computed, ref, shallowRef } from 'vue'
import { safeUrl } from '../../../calendar.js'
import { Input } from '@/components/ui/input'
import { Sheet, SheetContent, SheetDescription, SheetHeader, SheetTitle } from '@/components/ui/sheet'
import Block from '@/components/Block.vue'
import OutLink from '@/components/OutLink.vue'
import Picture from '@/components/Picture.vue'
import { heroArt } from '@/app/art.js'
import { useGame } from '../use-game.js'
import Part from './Part.vue'
import { membersOf } from './assets.js'
import { filterEntries, list } from './model.js'

const { snapshots } = useGame()
const entries = computed(() => list(snapshots.value.teams?.payload?.entries))
const search = ref(''), rows = computed(() => filterEntries(entries.value, { search: search.value }))
const opened = ref(false), team = shallowRef(null)
function open(entry) { team.value = entry; opened.value = true }
const title = entry => entry.name || '未命名配队', pictures = entry => (Array.isArray(entry.image_urls) ? entry.image_urls : []).map(safeUrl).filter(Boolean)
const COLUMNS = ['', 'grid-cols-1', 'grid-cols-2', 'grid-cols-3', 'grid-cols-4']
</script>
<template>
  <Block plain title="官方配队" note="塔吉多的官方推荐">
    <template v-if="entries.length" #actions><div class="flex items-center gap-3 max-sm:w-full"><span class="text-muted-foreground order-last text-[13px] sm:order-first" :class="!search.trim() && 'sr-only'" role="status">显示 {{ rows.length }} / {{ entries.length }} 项</span><Input v-model="search" type="search" class="h-9 w-full sm:w-56" aria-label="搜索配队" placeholder="角色、名称或说明" autocomplete="off" /></div></template>
    <Part cap="teams" name="官方配队" :empty="payload => !list(payload.entries).length" empty-text="目前没有官方配队推荐">
      <p v-if="!rows.length" class="panel text-muted-foreground px-4 py-8 text-center">没有符合搜索的配队。</p>
      <ul v-else class="grid gap-4 md:gap-5 lg:grid-cols-2 3xl:grid-cols-3">
        <li v-for="(entry, index) in rows" :key="`${entry.id}-${index}`" class="flex">
          <button type="button" class="panel group/team hover:border-(--line) focus-visible:ring-ring/50 flex w-full flex-col overflow-hidden text-left outline-none focus-visible:ring-3" @click="open(entry)">
            <span v-for="members in [membersOf(entry)]" :key="0" aria-hidden="true" class="on-art grid h-56 w-full shrink-0 gap-[3px] bg-[rgb(var(--shade))] md:h-[21.25rem]" :class="COLUMNS[members.length] || COLUMNS[1]">
              <span v-for="member in members" :key="member.card" class="relative overflow-hidden"><Picture :candidates="members.length === 1 ? [member.poster, member.card] : [member.card]" class="absolute inset-0 size-full object-cover transition-transform duration-500 group-hover/team:scale-[1.04]" :class="members.length === 1 ? 'object-[50%_22%]' : 'object-[50%_6%]'" /><span class="title absolute inset-x-0 bottom-0 bg-linear-to-t from-[rgb(var(--shade)/0.94)] from-24% to-transparent px-2.5 pt-10 pb-2 text-sm leading-tight md:px-3.5 md:pt-12 md:pb-3 md:text-[17px]">{{ member.name }}</span></span>
              <span v-if="!members.length" class="relative overflow-hidden"><Picture :candidates="pictures(entry)" class="absolute inset-0 size-full object-cover object-[50%_15%] transition-transform duration-500 group-hover/team:scale-[1.04]"><Picture :candidates="[heroArt('nte')]" class="absolute inset-0 size-full object-cover opacity-55" /><Picture :candidates="[entry.icon_url]" class="absolute bottom-0 left-1/2 aspect-square h-[88%] -translate-x-1/2 object-cover [mask-image:linear-gradient(90deg,transparent,#000_16%,#000_84%,transparent),linear-gradient(transparent,#000_8%,#000_78%,transparent)] [mask-composite:intersect]" /></Picture></span>
            </span>
            <span class="block w-full flex-1 border-t-2 border-t-(--line) px-4 pt-3.5 pb-4 md:px-5">
              <span class="flex items-baseline justify-between gap-3"><span class="title min-w-0 text-lg leading-snug [overflow-wrap:anywhere] md:text-xl">{{ title(entry) }}</span><span v-if="pictures(entry).length" class="text-muted-foreground shrink-0 text-[13px]">{{ pictures(entry).length }} 张原图</span></span>
              <span class="text-muted-foreground mt-1 line-clamp-2 [overflow-wrap:anywhere]">{{ entry.description || '没有提供说明' }}</span>
            </span>
          </button>
        </li>
      </ul>
    </Part>
    <Sheet v-model:open="opened">
      <SheetContent class="line-nte gap-0 data-[side=right]:w-full data-[side=right]:sm:max-w-2xl">
        <template v-if="team">
          <SheetHeader class="border-b px-5 py-4 pr-14"><SheetTitle class="title text-2xl leading-snug [overflow-wrap:anywhere]">{{ title(team) }}</SheetTitle><SheetDescription>塔吉多官方配队推荐</SheetDescription></SheetHeader>
          <div class="focus-visible:ring-ring/50 flex flex-1 flex-col gap-5 overflow-y-auto overscroll-contain px-5 py-5 outline-none focus-visible:ring-3 focus-visible:ring-inset" tabindex="0" role="region" aria-label="配队说明">
            <p class="max-w-prose text-base leading-relaxed whitespace-pre-wrap [overflow-wrap:anywhere]" :class="!team.description && 'text-muted-foreground'">{{ team.description || '来源没有提供说明。' }}</p>
            <figure v-for="(url, index) in pictures(team)" :key="index"><Picture :candidates="[url]" :alt="`${title(team)}，图片 ${index + 1}`" class="h-auto max-w-full rounded-md"><p class="text-muted-foreground border-y py-4">图片暂时打不开。</p></Picture><figcaption class="mt-1.5 text-[13px]"><OutLink :href="url" class="max-md:min-h-11 max-md:items-center">打开原图 {{ index + 1 }}</OutLink></figcaption></figure>
          </div>
        </template>
      </SheetContent>
    </Sheet>
  </Block>
</template>
