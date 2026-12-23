<script setup>
import { computed } from 'vue'
import { ChevronDownIcon } from '@lucide/vue'
import RolePart from '@/components/RolePart.vue'
import RoleSkills from '@/components/RoleSkills.vue'
import Artwork from './Artwork.vue'
import { equipmentRows, tacticalItem } from './loadout.js'
import { nameOf, rows, shown, timeOf } from './profile.js'
/** Skills, equipment, essence and tactical item of one operator, as the source reported them. Level and weapon stand above, in OperatorSheet.vue. */
const props = defineProps({ operator: { type: Object, required: true } })
const gem = computed(() => props.operator.weapon?.gem || null), slots = computed(() => equipmentRows(props.operator)), tactical = computed(() => tacticalItem(props.operator.tactical_item))
const skills = computed(() => rows(props.operator.skills).map(skill => ({ label: nameOf(skill), level: skill.level, note: skill.mastery != null ? `专精 ${skill.mastery}` : '' })))
const LINE = 'flex min-h-11 items-center gap-3 border-b py-1.5'
</script>
<template>
  <div>
    <!-- Nine levels and three of mastery. -->
    <RolePart title="技能"><RoleSkills v-if="skills.length" :skills="skills" :top="12" /><p v-else class="text-muted-foreground">技能资料未知。</p></RolePart>
    <RolePart title="装备"><ul class="border-t"><li v-for="slot in slots" :key="slot.key" :class="LINE"><span class="text-muted-foreground w-16 shrink-0">{{ slot.label }}</span><template v-if="slot.item"><Artwork v-if="slot.item.icon_url" :src="slot.item.icon_url" :name="nameOf(slot.item)" class="size-8" /><b class="min-w-0 flex-1 text-right font-bold [overflow-wrap:anywhere]">{{ nameOf(slot.item) }}</b><span class="text-muted-foreground w-14 shrink-0 text-right">{{ slot.item.level == null ? '未知' : `${slot.item.level} 级` }}</span></template><span v-else class="text-muted-foreground flex-1 text-right">来源没有提供这个槽位</span></li></ul></RolePart>
    <RolePart title="基质与突破"><ul class="border-t"><li :class="LINE"><span class="text-muted-foreground w-16 shrink-0">基质</span><Artwork v-if="gem?.icon_url" :src="gem.icon_url" name="基质" class="size-8" /><span class="min-w-0 flex-1 text-right"><b class="font-bold">{{ nameOf(gem) }}</b><span v-for="(term, index) in rows(gem?.terms)" :key="index" class="text-muted-foreground block text-[13px]">{{ nameOf(term) }} {{ shown(term.cost) }}</span></span></li><li :class="LINE"><span class="text-muted-foreground flex-1">武器突破</span><b class="font-bold">{{ shown(operator.weapon?.breakthrough_level) }}</b></li></ul></RolePart>
    <RolePart title="战术道具"><p v-if="!tactical" class="text-muted-foreground border-y py-2.5">来源没有提供战术道具，不能判断是否装备。</p>
      <component :is="tactical.effects.length ? 'details' : 'div'" v-else class="group/item border-y"><component :is="tactical.effects.length ? 'summary' : 'p'" class="focus-visible:ring-ring/50 flex min-h-11 list-none items-center gap-3 rounded-sm outline-none focus-visible:ring-3 [&::-webkit-details-marker]:hidden" :class="tactical.effects.length && 'cursor-pointer'"><Artwork v-if="tactical.icon_url" :src="tactical.icon_url" :name="tactical.name" class="size-8" /><b class="min-w-0 flex-1 font-bold [overflow-wrap:anywhere]">{{ tactical.name }}</b><span class="text-muted-foreground">稀有度 {{ shown(tactical.rarity) }}</span><ChevronDownIcon v-if="tactical.effects.length" class="text-muted-foreground size-4 transition-transform group-open/item:rotate-180" aria-hidden="true" /></component>
        <template v-if="tactical.effects.length"><dl class="flex flex-col gap-2 pb-3"><div v-for="[label, value] in tactical.effects" :key="label"><dt class="text-muted-foreground text-[13px]">{{ label }}</dt><dd class="whitespace-pre-line [overflow-wrap:anywhere]">{{ value }}</dd></div></dl><p v-if="tactical.hasParameters" class="text-muted-foreground pb-3 text-[13px]">花括号里是来源的参数，没有代入数值。</p></template><p v-else class="text-muted-foreground pb-2.5 text-[13px]">来源没有提供效果说明。</p></component></RolePart>
    <p class="text-muted-foreground mt-5 flex justify-between gap-3 border-y py-2.5">获得时间<span :class="operator.obtained_at && 'text-foreground font-bold'">{{ operator.obtained_at ? timeOf(operator.obtained_at) : '未提供' }}</span></p>
  </div>
</template>
