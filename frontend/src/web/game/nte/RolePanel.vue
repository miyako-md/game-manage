<script setup>
import { computed, shallowRef } from 'vue'
import { displayRoleValue, roleId } from '../../../nte-roles.js'
import { nteNamedIcon, nteSkillIcon } from '../../../nte-icons.js'
import Facts from '@/components/Facts.vue'
import RoleAssessment from '@/tools/RoleAssessment.vue'
import { useGame } from '../use-game.js'
import EquippedSet from './EquippedSet.vue'
import Thumb from './Thumb.vue'
import { attributes, awakenings, list, show } from './model.js'

/** What the source tells about one of the reader's characters. Effect texts are left out: their numbers cannot be checked. */
const props = defineProps({ role: { type: Object, required: true } })
const { scope } = useGame()
// The score read by RoleAssessment also marks the single pieces.
const score = shallowRef(null)
const numbers = computed(() => [['等级', props.role.level], ['觉醒', props.role.awaken_level], ['混频', props.role.mix_level], ['羁遇累计经验', props.role.affinity_exp]])
const facts = rows => rows.map(row => [displayRoleValue(row.name), row.value])
const stats = computed(() => attributes(props.role)), weapon = computed(() => props.role.weapon), names = computed(() => awakenings(props.role))
const level = value => value == null ? '未提供' : `${value} 级`
</script>
<template>
  <div class="flex flex-col gap-7">
    <dl class="flex flex-wrap gap-x-8 gap-y-3"><div v-for="[label, value] in numbers" :key="label"><dt class="text-muted-foreground text-[13px]">{{ label }}</dt><dd class="text-2xl font-semibold" :class="value == null && 'text-muted-foreground'">{{ show(value) }}</dd></div></dl>
    <RoleAssessment v-if="roleId(role)" game="nte" auto-load :character-id="roleId(role)" :scope-key="scope" @assessment="value => score = value" />
    <p v-else class="text-muted-foreground">来源没有提供角色编号，不能评分。</p>
    <section aria-label="弧盘"><h3 class="pb-1 font-semibold">弧盘</h3>
      <template v-if="weapon"><div class="flex items-center gap-3 border-y py-2.5"><Thumb :candidates="[nteNamedIcon('weapons', weapon.name)]" :name="weapon.name || '弧盘'" /><div class="min-w-0"><p class="font-medium [overflow-wrap:anywhere]">{{ displayRoleValue(weapon.name) }}</p><p class="text-muted-foreground text-[13px]">品质 {{ show(weapon.quality) }} · 等级 {{ show(weapon.level) }} · 混频 {{ show(weapon.mix_level) }} · 突破 {{ show(weapon.breakthrough_level) }}</p></div></div><Facts wide :rows="facts(list(weapon.properties))" /></template>
      <p v-else class="text-muted-foreground border-y py-3">没有提供弧盘。</p></section>
    <section aria-label="属性"><h3 class="pb-1 font-semibold">属性</h3>
      <Facts v-if="stats.shown.length" wide class="border-t" :rows="facts(stats.shown)" /><p v-else class="text-muted-foreground border-y py-3">没有提供属性。</p>
      <details v-if="stats.zero.length" class="mt-2"><summary class="text-muted-foreground cursor-pointer text-[13px]">另有 {{ stats.zero.length }} 项为 0</summary><Facts wide :rows="facts(stats.zero)" /></details></section>
    <section v-for="[title, rows] in [['战技', list(role.skills)], ['城区技能', list(role.city_skills)]]" :key="title" :aria-label="title"><h3 class="pb-1 font-semibold">{{ title }}</h3>
      <ul v-if="rows.length" class="grid gap-x-8 border-t sm:grid-cols-2"><li v-for="(skill, index) in rows" :key="index" class="flex items-center gap-3 border-b py-2"><Thumb :candidates="[nteSkillIcon(role.id, skill.name)]" :name="skill.name || '技能'" glyph class="size-8" /><span class="min-w-0 flex-1 [overflow-wrap:anywhere]">{{ displayRoleValue(skill.name) }}</span><span :class="skill.level == null ? 'text-muted-foreground' : 'font-medium'">{{ level(skill.level) }}</span></li></ul>
      <p v-else class="text-muted-foreground border-y py-3">没有提供{{ title }}。</p></section>
    <section aria-label="觉醒"><h3 class="pb-1 font-semibold">已有的觉醒</h3><p class="border-y py-3" :class="!names.length && 'text-muted-foreground'">{{ names.length ? names.join('、') : '没有提供觉醒资料。' }}</p></section>
    <EquippedSet :suit="role.suit" :score="score" />
  </div>
</template>
