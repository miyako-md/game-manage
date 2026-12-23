<script setup>
import { computed } from 'vue'
import Facts from '@/components/Facts.vue'
import Artwork from './Artwork.vue'
import { equipmentRows, tacticalItem } from './loadout.js'
import { nameOf, rows, shown, timeOf } from './profile.js'
/** Weapon, equipment, skills and tactical item of one operator, as the source reported them. */
const props = defineProps({ operator: { type: Object, required: true } })
const weapon = computed(() => props.operator.weapon || {}), gem = computed(() => weapon.value.gem || null), slots = computed(() => equipmentRows(props.operator)), skills = computed(() => rows(props.operator.skills)), tactical = computed(() => tacticalItem(props.operator.tactical_item))
const facts = computed(() => [['等级', props.operator.level], ['潜能', props.operator.potential], ['精英阶段', props.operator.evolve_phase ?? props.operator.phase], ['获得时间', props.operator.obtained_at ? timeOf(props.operator.obtained_at) : null]])
</script>
<template>
  <div class="flex flex-col gap-6">
    <div class="flex gap-4"><Artwork portrait :operator="operator" class="h-52 w-40 text-3xl" /><Facts :rows="facts" class="flex-1 content-start" /></div>
    <section><h3 class="border-b pb-1.5 font-semibold">武器与基质</h3>
      <div class="flex items-center gap-3 border-b py-2.5"><Artwork :src="weapon.icon_url" :name="nameOf(weapon)" class="size-12" /><div class="min-w-0"><p class="font-medium [overflow-wrap:anywhere]">{{ nameOf(operator.weapon) }}</p><p class="text-muted-foreground text-[13px]">等级 {{ shown(weapon.level) }}，精炼 {{ shown(weapon.refine_level) }}，突破 {{ shown(weapon.breakthrough_level) }}</p></div></div>
      <div class="flex items-start gap-3 border-b py-2.5"><Artwork :src="gem?.icon_url" name="基质" class="size-12" /><div class="min-w-0"><p class="font-medium">基质 {{ nameOf(gem) }}</p><ul v-if="rows(gem?.terms).length" class="text-[13px]"><li v-for="(term, index) in rows(gem.terms)" :key="index">{{ nameOf(term) }} <b :class="term.cost == null ? 'text-muted-foreground font-normal' : 'font-semibold'">{{ shown(term.cost) }}</b></li></ul></div></div>
    </section>
    <section><h3 class="border-b pb-1.5 font-semibold">装备</h3><ul><li v-for="slot in slots" :key="slot.key" class="flex items-center gap-3 border-b py-2"><Artwork :src="slot.item?.icon_url" :name="slot.item ? nameOf(slot.item) : slot.label" class="size-10" /><div class="min-w-0 flex-1"><p class="text-muted-foreground text-[13px]">{{ slot.label }}</p><p class="[overflow-wrap:anywhere]" :class="slot.item ? 'font-medium' : 'text-muted-foreground'">{{ slot.item ? nameOf(slot.item) : '来源没有提供这个槽位' }}</p></div><span v-if="slot.item" class="shrink-0">等级 {{ shown(slot.item.level) }}</span></li></ul></section>
    <section><h3 class="border-b pb-1.5 font-semibold">技能</h3><p v-if="!skills.length" class="text-muted-foreground border-b py-2.5">技能资料未知。</p><ul v-else><li v-for="(skill, index) in skills" :key="skill.id || index" class="flex items-center gap-3 border-b py-2"><Artwork :src="skill.icon_url" :name="nameOf(skill)" class="size-10" /><span class="min-w-0 flex-1 font-medium [overflow-wrap:anywhere]">{{ nameOf(skill) }}</span><span class="shrink-0 text-right">等级 {{ shown(skill.level) }}<span v-if="skill.mastery != null" class="text-muted-foreground block text-[13px]">专精 {{ skill.mastery }}</span></span></li></ul></section>
    <section><h3 class="border-b pb-1.5 font-semibold">战术道具</h3><p v-if="!tactical" class="text-muted-foreground border-b py-2.5">来源没有提供战术道具，不能判断是否装备。</p><template v-else>
      <div class="flex items-center gap-3 border-b py-2.5"><Artwork :src="tactical.icon_url" :name="tactical.name" class="size-10" /><div class="min-w-0"><p class="font-medium [overflow-wrap:anywhere]">{{ tactical.name }}</p><p class="text-muted-foreground text-[13px]">稀有度 {{ shown(tactical.rarity) }}</p></div></div>
      <details v-if="tactical.effects.length" class="mt-2"><summary class="cursor-pointer font-medium">效果说明</summary><dl class="mt-1.5 flex flex-col gap-2"><div v-for="[label, value] in tactical.effects" :key="label"><dt class="text-muted-foreground text-[13px]">{{ label }}</dt><dd class="whitespace-pre-line [overflow-wrap:anywhere]">{{ value }}</dd></div></dl><p v-if="tactical.hasParameters" class="text-muted-foreground mt-2 text-[13px]">花括号里是来源的参数，没有代入数值。</p></details><p v-else class="text-muted-foreground mt-2 text-[13px]">来源没有提供效果说明。</p>
    </template></section>
  </div>
</template>
