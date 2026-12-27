<script setup>
import { computed, ref } from 'vue'
import EquipmentSummary from '@/components/EquipmentSummary.vue'
import { nteBadges, nteStatFlags } from '../../../assessment-display.js'
import { displayRoleValue } from '../../../nte-roles.js'
import { nteNamedIcon } from '../../../nte-icons.js'
import { Button } from '@/components/ui/button'
import RolePart from '@/components/RolePart.vue'
import StatWeight from '@/components/StatWeight.vue'
import DriveShape from './DriveShape.vue'
import Thumb from './Thumb.vue'
import { list, pieceGroups, show } from './model.js'
/** Each piece uses one source for both its grade and its stat highlights. */
const props = defineProps({ suit: Object, score: Object, reviewed: Map })
const pieces = computed(() => pieceGroups(props.suit).flatMap(group => group.pieces.map(piece => ({ piece, kind: group.key, label: group.label })))), unfolded = ref(false)
const badges = computed(() => props.reviewed ?? nteBadges(props.score, props.suit))
const flags = computed(() => props.reviewed ? new Map() : nteStatFlags(props.score, props.suit))
const toneOf = (piece, part, index) => part === 'sub' ? props.reviewed?.get(piece)?.tones[index] : ''
const statRows = rows => Array.isArray(rows) ? rows.flatMap((stat, index) => stat && typeof stat === 'object' ? [{ stat, index }] : []) : []
const counts = (piece, kind, stat) => flags.value.get(piece)?.get(`${kind}:${String(stat.id ?? '').toLowerCase()}`) === true
const first = piece => list(piece.main_properties)[0]
const KINDS = [['main', 'main_properties', '主属性'], ['sub', 'properties', '副属性']]
</script>
<template>
  <RolePart title="卡带与驱动" :note="suit ? [suit.name, suit.activation_count != null && '激活数 ' + show(suit.activation_count)].filter(Boolean).join('，') : ''">
    <template v-if="pieces.length" #actions><Button size="sm" variant="ghost" :aria-expanded="unfolded" @click="unfolded = !unfolded">{{ unfolded ? '收起词条' : '展开词条' }}</Button></template>
    <slot />
    <p v-if="!suit" class="text-muted-foreground border-y py-2.5">没有提供已装备的套装。</p>
    <p v-else-if="!pieces.length" class="text-muted-foreground border-y py-2.5">没有提供卡带和驱动的明细。</p>
    <ul v-else class="border-t"><li v-for="({ piece, kind, label }, index) in pieces" :key="index" class="border-b"><details class="group/piece" :open="unfolded">
      <EquipmentSummary :badge="badges.get(piece)">
        <template #icon><DriveShape v-if="kind === 'pie'" :id="piece.id" /><Thumb v-else :candidates="[nteNamedIcon('sets', suit.name)]" :name="piece.name || '卡带'" class="size-8" /></template>
        {{ kind === 'pie' && piece.name ? displayRoleValue(piece.name) : label }}
        <template v-if="first(piece)" #main>{{ displayRoleValue(first(piece).name) }} {{ displayRoleValue(first(piece).value) }}</template>
      </EquipmentSummary>
      <div class="pb-3 sm:pl-14.5"><p class="text-muted-foreground text-[13px]">{{ kind === 'pie' || !piece.name ? '' : `${displayRoleValue(piece.name)}，` }}等级 {{ show(piece.level) }}<template v-if="badges.get(piece)?.value != null">，满分 {{ badges.get(piece).max }}</template></p>
        <p v-if="reviewed?.get(piece)?.advice" class="text-(--line-text) mt-1 text-[13px]">{{ reviewed.get(piece).advice }}</p>
        <dl class="mt-1.5 grid gap-x-8 gap-y-2 sm:grid-cols-2"><div v-for="[part, field, title] in KINDS" :key="part"><dt class="text-muted-foreground text-[13px]">{{ title }}</dt><dd v-if="!list(piece[field]).length" class="text-muted-foreground">未提供</dd><dd v-for="{ stat, index: place } in statRows(piece[field])" :key="place" class="flex justify-between gap-3 py-0.5" :class="counts(piece, part, stat) && 'font-bold text-(--line-text)'"><span><StatWeight :tone="toneOf(piece, part, place)" />{{ displayRoleValue(stat.name) }}</span><span>{{ displayRoleValue(stat.value) }}</span></dd></div></dl></div>
    </details></li></ul>
    <p v-if="!reviewed && badges.size" class="text-muted-foreground mt-2 text-[13px]">展开后，加粗的属性计入评分，不能评分的装备不显示分数。</p>
  </RolePart>
</template>
