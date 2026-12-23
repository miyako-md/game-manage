<script setup>
import { computed, ref } from 'vue'
import { ChevronDownIcon } from '@lucide/vue'
import { nteBadges, nteStatFlags } from '../../../assessment-display.js'
import { displayRoleValue } from '../../../nte-roles.js'
import { nteNamedIcon } from '../../../nte-icons.js'
import { Button } from '@/components/ui/button'
import RolePart from '@/components/RolePart.vue'
import DriveShape from './DriveShape.vue'
import Thumb from './Thumb.vue'
import { list, pieceGroups, show } from './model.js'
/** The equipped cartridge and drives, one line each that opens to all its stats. A piece shows its score only when it was scored as this very piece; whose weights it uses stands below, in RoleAssessment.vue. */
const props = defineProps({ suit: Object, score: Object })
const pieces = computed(() => pieceGroups(props.suit).flatMap(group => group.pieces.map(piece => ({ piece, kind: group.key, label: group.label })))), unfolded = ref(false)
const badges = computed(() => nteBadges(props.score, props.suit)), flags = computed(() => nteStatFlags(props.score, props.suit))
const counts = (piece, kind, stat) => flags.value.get(piece)?.get(`${kind}:${String(stat.id ?? '').toLowerCase()}`) === true
const first = piece => list(piece.main_properties)[0]
const KINDS = [['main', 'main_properties', '主属性'], ['sub', 'properties', '副属性']]
</script>
<template>
  <RolePart title="卡带与驱动" :note="suit ? `${displayRoleValue(suit.name)}，激活数 ${show(suit.activation_count)}` : ''">
    <template v-if="pieces.length" #actions><Button size="sm" variant="ghost" :aria-expanded="unfolded" @click="unfolded = !unfolded">{{ unfolded ? '收起词条' : '展开词条' }}</Button></template>
    <p v-if="!suit" class="text-muted-foreground border-y py-2.5">没有提供已装备的套装。</p>
    <p v-else-if="!pieces.length" class="text-muted-foreground border-y py-2.5">没有提供卡带和驱动的明细。</p>
    <ul v-else class="border-t"><li v-for="({ piece, kind, label }, index) in pieces" :key="index" class="border-b"><details class="group/piece" :open="unfolded">
      <summary class="focus-visible:ring-ring/50 flex min-h-11 cursor-pointer list-none items-center gap-2.5 rounded-sm outline-none focus-visible:ring-3 [&::-webkit-details-marker]:hidden"><span class="flex w-12 shrink-0 justify-center"><DriveShape v-if="kind === 'pie'" :id="piece.id" /><Thumb v-else :candidates="[nteNamedIcon('sets', suit.name)]" :name="piece.name || '卡带'" class="size-8" /></span><span class="text-muted-foreground min-w-0 flex-1 py-1 leading-tight [overflow-wrap:anywhere]">{{ kind === 'pie' ? displayRoleValue(piece.name) : label }}</span><b v-if="first(piece)" class="font-bold">{{ displayRoleValue(first(piece).name) }} {{ displayRoleValue(first(piece).value) }}</b><span v-if="badges.get(piece)" class="w-19 shrink-0 text-right"><b class="num text-lg">{{ badges.get(piece).value }}</b><span class="sr-only"> / {{ badges.get(piece).max }} 分</span><b v-if="badges.get(piece).grade" class="ml-1 text-[13px] text-(--line-text)">{{ badges.get(piece).grade }}</b></span><ChevronDownIcon class="text-muted-foreground size-4 shrink-0 transition-transform group-open/piece:rotate-180" aria-hidden="true" /></summary>
      <div class="pb-3 sm:pl-14.5"><p class="text-muted-foreground text-[13px]">{{ kind === 'pie' ? '' : `${displayRoleValue(piece.name)}，` }}等级 {{ show(piece.level) }}<template v-if="badges.get(piece)">，满分 {{ badges.get(piece).max }}</template></p>
        <dl class="mt-1.5 grid gap-x-8 gap-y-2 sm:grid-cols-2"><div v-for="[part, field, title] in KINDS" :key="part"><dt class="text-muted-foreground text-[13px]">{{ title }}</dt><dd v-if="!list(piece[field]).length" class="text-muted-foreground">未提供</dd><dd v-for="(stat, place) in list(piece[field])" :key="place" class="flex justify-between gap-3 py-0.5" :class="counts(piece, part, stat) && 'font-bold text-(--line-text)'"><span>{{ displayRoleValue(stat.name) }}</span><span>{{ displayRoleValue(stat.value) }}</span></dd></div></dl></div>
    </details></li></ul>
    <p v-if="badges.size" class="text-muted-foreground mt-2 text-[13px]">展开后，加粗的属性计入评分，不能评分的装备不显示分数。</p>
  </RolePart>
</template>
