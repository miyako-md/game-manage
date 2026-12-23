<script setup>
import { computed } from 'vue'
import { CheckIcon } from '@lucide/vue'
import Block from '@/components/Block.vue'
import LineBadge from '@/components/LineBadge.vue'
import Meter from '@/components/Meter.vue'
import { gameAddress } from '@/app/router.js'
/** Daily and weekly progress by game. What rests on old data is said to be old, never done or open. */
const props = defineProps({ cards: { type: Array, required: true }, rows: { type: Array, required: true } })
const games = computed(() => props.cards.map(card => {
  const rows = props.rows.filter(row => row.game === card.game_id && row.kind === '日常'), current = rows.filter(row => row.group !== 'pending'), open = current.filter(row => !row.done).length
  return { ...card, rows, finished: current.length === rows.length && !open, note: open ? `还差 ${open} 项` : !current.length ? '待更新' : current.length < rows.length ? '部分待更新' : '都做完了' }
}).filter(card => card.rows.length))
const nameOf = row => row.total == null ? row.title.replace(/剩余$/, '') : row.title
const words = row => row.detail.replace(/^每[日周]，/, '').replace(/^剩/, '还剩')
</script>
<template>
  <Block title="今天还没做" plain>
    <!-- As high as the switch of the panel beside it, so that both panels start on one line. -->
    <template #actions><i class="hidden h-9 xl:block" aria-hidden="true" /></template>
    <p v-if="!games.length" class="panel text-muted-foreground px-4 py-5">还没有读到日常进度。</p>
    <div class="grid gap-3 md:max-xl:grid-cols-3">
      <a v-for="card in games" :key="card.game_id" :href="gameAddress(card.game_id)" class="panel focus-visible:ring-ring/50 block px-[18px] pt-3.5 pb-3 transition-[border-color,transform] outline-none hover:-translate-y-px hover:border-[color-mix(in_oklab,var(--line)_45%,var(--border))] focus-visible:ring-3" :class="'line-' + card.game_id">
        <h3 class="mb-2 flex items-center gap-2.5 text-[15.5px] font-semibold"><LineBadge :game="card.game_id" class="size-[26px]" />{{ card.display_name }}<span class="ml-auto rounded-full px-2.5 py-0.5 text-[12.5px]" :class="card.finished ? 'bg-[color-mix(in_oklab,var(--line)_15%,transparent)] text-(--line-text)' : 'bg-muted text-muted-foreground'">{{ card.note }}</span></h3>
        <p v-for="row in card.rows" :key="row.id" class="grid min-h-8 grid-cols-[minmax(5em,auto)_minmax(1rem,1fr)_auto] items-center gap-3 text-[14.5px]" :class="(row.done || row.group === 'pending') && 'text-muted-foreground'">
          <span>{{ nameOf(row) }}</span><Meter v-if="row.total != null" :value="row.current" :max="row.total" :game="row.game" :label="row.title" /><i v-else />
          <span v-if="row.done" class="flex min-w-16 items-center justify-end gap-1 text-sm font-semibold text-(--line-text)"><CheckIcon class="size-4" aria-hidden="true" />完成</span><span v-else-if="row.total != null" class="num min-w-16 text-right text-lg leading-none">{{ row.current }}<small class="text-muted-foreground ml-1 text-[13.5px]">/ {{ row.total }}</small></span><span v-else-if="row.group === 'pending'" class="text-[13px]">{{ words(row) }}</span><b v-else class="num text-lg leading-none">{{ words(row) }}</b>
        </p>
      </a>
    </div>
  </Block>
</template>
