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
  return { ...card, rows, note: !rows.length ? '' : !current.length ? '待更新' : open ? `还差 ${open} 项` : '都做完了' }
}).filter(card => card.rows.length))
</script>
<template>
  <Block title="今天还没做" plain>
    <p v-if="!games.length" class="panel text-muted-foreground px-4 py-5">还没有读到日常进度。</p>
    <div class="grid gap-3 md:max-xl:grid-cols-3">
      <a v-for="card in games" :key="card.game_id" :href="gameAddress(card.game_id)" class="panel hover:border-(--line) focus-visible:ring-ring/50 block px-4 py-3 outline-none focus-visible:ring-3" :class="'line-' + card.game_id">
        <h3 class="mb-1.5 flex items-center gap-2.5 text-[15px] font-semibold"><LineBadge :game="card.game_id" />{{ card.display_name }}<span class="bg-muted text-muted-foreground ml-auto rounded-full px-2.5 py-0.5 text-xs font-medium">{{ card.note }}</span></h3>
        <p v-for="row in card.rows" :key="row.id" class="grid min-h-8 grid-cols-[minmax(4.5rem,auto)_minmax(2rem,1fr)_auto] items-center gap-3" :class="(row.done || row.group === 'pending') && 'text-muted-foreground'">
          <span>{{ row.title }}</span><Meter v-if="row.total != null" :value="row.current" :max="row.total" :game="row.game" :label="row.title" /><i v-else />
          <span v-if="row.done" class="flex items-center gap-1 text-[13px] font-medium text-(--line-text)"><CheckIcon class="size-4" aria-hidden="true" />完成</span><span v-else-if="row.total != null"><b class="text-base font-semibold">{{ row.current }}</b> / {{ row.total }}</span><span v-else class="font-medium">{{ row.detail.replace(/^每[日周]，/, '') }}</span>
        </p>
      </a>
    </div>
  </Block>
</template>
