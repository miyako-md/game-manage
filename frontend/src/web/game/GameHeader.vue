<script setup>
import { nextTick, ref, watch } from 'vue'
import { heroCandidates, newestFull } from '@/app/art.js'
import { archiveOf, gameOf } from '@/app/games.js'
import { gameAddress } from '@/app/router.js'
import Picture from '@/components/Picture.vue'

const props = defineProps({ game: { type: String, required: true }, tabs: { type: Array, required: true }, current: String, select: Function })
const archive = archiveOf(props.game)
const POSITIONS = {
  wuthering_waves: 'object-[50%_36%] max-md:h-[72%]',
  nte: 'object-[50%_20%] max-md:h-[72%]',
  endfield: 'object-[50%_46%] max-md:h-[72%]',
  arknights: 'object-[64%_12%] max-md:translate-y-11 max-md:object-[52%_12%] max-md:[mask-image:linear-gradient(transparent,black_18%)]',
  star_rail: 'object-[54%_37%] max-md:translate-y-6 max-md:object-[50%_35%] max-md:[mask-image:linear-gradient(transparent,black_18%)]',
}

function pick(event, tab) {
  if (!props.select) return
  event.preventDefault()
  props.select(tab)
}

// A long row of tabs opens on the current one. Only the row scrolls, never the page.
const strip = ref(null), head = ref(null)
watch([() => props.current, strip], async ([tab], [before]) => {
  await nextTick()
  // A reader below the page's head stays there: the new tab starts right under the row of tabs.
  if (tab && before && tab !== before && head.value && scrollY > head.value.offsetHeight) scrollTo({ top: head.value.offsetHeight, behavior: 'instant' })
  const link = strip.value?.querySelector('[aria-current=page]')
  if (link) strip.value.scrollLeft += link.getBoundingClientRect().left - strip.value.getBoundingClientRect().left - (strip.value.clientWidth - link.offsetWidth) / 2
})
</script>
<template>
  <header ref="head" class="page-head on-art relative isolate overflow-hidden bg-[#0b0e12]">
    <Picture :candidates="heroCandidates(game)" class="absolute inset-0 size-full object-cover" :class="POSITIONS[game]" eager />
    <Picture v-if="game === 'wuthering_waves'" :candidates="[newestFull]" class="absolute top-2 right-[7%] h-[53rem] max-w-none max-md:top-3 max-md:-right-[4%] max-md:h-auto max-md:w-[108%]" eager />
    <div class="absolute inset-0" :class="archive
      ? 'bg-[linear-gradient(90deg,rgb(var(--shade)/0.92),rgb(var(--shade)/0.58)_34%,transparent_66%),linear-gradient(0deg,rgb(var(--shade)/0.66),transparent_54%)] max-md:bg-[linear-gradient(90deg,rgb(var(--shade)/0.82),transparent_95%),linear-gradient(0deg,rgb(var(--shade)/0.9),transparent_70%)]'
      : 'bg-[linear-gradient(0deg,rgb(var(--shade)/0.94),rgb(var(--shade)/0.3)_34%,transparent_60%),linear-gradient(90deg,rgb(var(--shade)/0.92),rgb(var(--shade)/0.62)_36%,transparent_68%)] max-md:bg-[linear-gradient(0deg,rgb(var(--shade))_30%,rgb(var(--shade)/0.74)_58%,transparent_88%)]'" />
    <div class="wrap relative flex flex-col justify-center py-7" :class="archive
      ? 'min-h-64 items-start gap-4 md:min-h-72 3xl:min-h-88'
      : 'min-h-[20rem] 3xl:min-h-[23rem] gap-5 max-md:gap-4 max-md:pt-40 max-md:pb-5'">
      <slot />
    </div>
  </header>
  <nav v-if="tabs.length" :aria-label="gameOf(game).display_name + '的栏目'" class="bg-background/95 sticky top-0 z-20 border-b backdrop-blur">
    <ul ref="strip" class="wrap slide flex gap-1 overflow-x-auto [scrollbar-width:none]" :class="archive && 'max-md:justify-between'">
      <li v-for="tab in tabs" :key="tab.id" :class="archive ? 'md:first:-ml-4' : 'first:-ml-4'">
        <a :href="gameAddress(game, tab.id)" :aria-current="tab.id === current ? 'page' : undefined"
          class="tab-mark text-muted-foreground hover:text-foreground aria-[current=page]:text-foreground focus-visible:ring-ring/50 relative flex h-14 items-center px-4 text-[15px] whitespace-nowrap outline-none aria-[current=page]:font-semibold focus-visible:ring-3 focus-visible:ring-inset"
          :class="archive && 'max-md:h-13 max-md:px-1.5 max-md:text-[clamp(0.75rem,3.5vw,0.9375rem)]'"
          @click.exact="pick($event, tab.id)">{{ tab.label }}</a>
      </li>
    </ul>
  </nav>
</template>
