<script setup>
import { computed } from 'vue'
import { attributionLabel, isDefaultScore, nteBadges, nteStatFlags } from '../../../assessment-display.js'
import { displayRoleValue } from '../../../nte-roles.js'
import { nteNamedIcon } from '../../../nte-icons.js'
import { Badge } from '@/components/ui/badge'
import DriveShape from './DriveShape.vue'
import Thumb from './Thumb.vue'
import { list, pieceGroups, show } from './model.js'
/** The equipped cartridge and drives. A piece shows its score only when it was scored as this very piece. */
const props = defineProps({ suit: Object, score: Object })
const groups = computed(() => pieceGroups(props.suit)), badges = computed(() => nteBadges(props.score, props.suit)), flags = computed(() => nteStatFlags(props.score, props.suit))
const counts = (piece, kind, stat) => flags.value.get(piece)?.get(`${kind}:${String(stat.id ?? '').toLowerCase()}`) === true
const credit = computed(() => badges.value.size ? [isDefaultScore(props.score) ? '单件评分使用默认权重，非官方' : '单件评分使用你自己的权重', attributionLabel(props.score)].filter(Boolean).join('，') : '')
const KINDS = [['main', 'main_properties', '主属性'], ['sub', 'properties', '副属性']]
</script>
<template>
  <section aria-label="卡带与驱动"><h3 class="pb-1 font-semibold">卡带与驱动</h3>
    <p v-if="!suit" class="text-muted-foreground border-y py-3">没有提供已装备的套装。</p>
    <template v-else>
      <div class="flex items-center gap-3 border-y py-2.5"><Thumb :candidates="[nteNamedIcon('sets', suit.name)]" :name="suit.name || '套装'" /><div><p class="font-medium">{{ displayRoleValue(suit.name) }}</p><p class="text-muted-foreground text-[13px]">激活数 {{ show(suit.activation_count) }}</p></div></div>
      <p v-if="!groups.length" class="text-muted-foreground border-b py-3">没有提供卡带和驱动的明细。</p>
      <div v-for="group in groups" :key="group.key" class="mt-4"><h4 class="text-muted-foreground text-[13px]">{{ group.label }}，{{ group.pieces.length }} 件</h4>
        <ul class="border-t"><li v-for="(piece, index) in group.pieces" :key="index" class="grid grid-cols-[3rem_minmax(0,1fr)_auto] gap-x-3 gap-y-1.5 border-b py-3">
          <DriveShape v-if="group.key === 'pie'" :id="piece.id" class="mt-1" /><Thumb v-else :candidates="[nteNamedIcon('sets', suit.name)]" :name="piece.name || '卡带'" />
          <div class="min-w-0"><p class="font-medium [overflow-wrap:anywhere]">{{ displayRoleValue(piece.name) }}</p><p class="text-muted-foreground text-[13px]">等级 {{ show(piece.level) }}</p></div>
          <p v-if="badges.get(piece)" class="text-right" :aria-label="`单件评分 ${badges.get(piece).value}，满分 ${badges.get(piece).max}${badges.get(piece).grade ? `，等级 ${badges.get(piece).grade}` : ''}`"><b class="text-lg font-semibold">{{ badges.get(piece).value }}</b><span class="text-muted-foreground text-[13px]"> / {{ badges.get(piece).max }}</span><Badge v-if="badges.get(piece).grade" variant="secondary" class="ml-2">{{ badges.get(piece).grade }}</Badge></p>
          <dl class="col-span-full grid gap-x-8 gap-y-1 sm:col-start-2 sm:grid-cols-2"><div v-for="[kind, field, label] in KINDS" :key="kind"><dt class="text-muted-foreground text-xs">{{ label }}</dt><dd v-if="!list(piece[field]).length" class="text-muted-foreground">未提供</dd><dd v-for="(stat, place) in list(piece[field])" :key="place" class="flex justify-between gap-3" :class="counts(piece, kind, stat) && 'font-semibold'"><span>{{ displayRoleValue(stat.name) }}</span><span>{{ displayRoleValue(stat.value) }}</span></dd></div></dl>
        </li></ul></div>
      <p v-if="credit" class="text-muted-foreground mt-2 text-[13px]">{{ credit }}。加粗的属性计入评分，不能评分的装备不显示分数。</p>
    </template>
  </section>
</template>
