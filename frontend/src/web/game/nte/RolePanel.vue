<script setup>
import { computed, ref, shallowRef } from 'vue'
import { equipmentMarks } from '../../../equipment-marks.js'
import { marksForPlay } from '../../../role-plays.js'
import EquipmentScoring from '@/components/EquipmentScoring.vue'
import { displayRoleValue, roleId } from '../../../nte-roles.js'
import RoleProgressPanel from '@/components/RoleProgressPanel.vue'
import { nteNamedIcon, nteSkillIcon } from '../../../nte-icons.js'
import Facts from '@/components/Facts.vue'
import RoleHead from '@/components/RoleHead.vue'
import RolePart from '@/components/RolePart.vue'
import RoleSkills from '@/components/RoleSkills.vue'
import RoleAssessment from '@/tools/RoleAssessment.vue'
import { useGame } from '../use-game.js'
import EquippedSet from './EquippedSet.vue'
import Thumb from './Thumb.vue'
import { attributes, awakenings, list, show } from './model.js'

/** What the source tells about one of the reader's characters. Effect texts are left out: their numbers cannot be checked. */
const props = defineProps({ role: { type: Object, required: true } })
const emit = defineEmits(['editing'])
const { scope, snapshots } = useGame()
// Keep the old weight editor and its scores separate from the reviewed list.
const score = shallowRef(null)
const original = ref(false), editing = ref(false)
const recommended = computed(() => {
  const reading = snapshots.value?.roles
  const marks = marksForPlay('nte', reading, roleId(props.role))
  if (!marks || !reading.payload.entries.includes(props.role)) return null
  return equipmentMarks('nte', marks, props.role.suit)
})
const reviewed = computed(() => original.value ? null : recommended.value)
function follow(state) {
  if (state.opened) original.value = true
  editing.value = state.opened
  emit('editing', state.opened)
}
const numbers = computed(() => [['等级', props.role.level], ['觉醒', props.role.awaken_level], ['混频', props.role.mix_level]])
const facts = rows => rows.map(row => [displayRoleValue(row.name), row.value])
const stats = computed(() => attributes(props.role)), weapon = computed(() => props.role.weapon), names = computed(() => awakenings(props.role))
const skills = computed(() => list(props.role.skills)), city = computed(() => list(props.role.city_skills))
const gear = computed(() => weapon.value ? { label: '弧盘', name: displayRoleValue(weapon.value.name), note: `${weapon.value.level == null ? '等级未知' : `${weapon.value.level} 级`}，混频 ${show(weapon.value.mix_level)}`, pictures: [nteNamedIcon('weapons', weapon.value.name)] } : { label: '弧盘', name: '没有提供' })
</script>
<template>
  <div>
    <RoleHead :numbers="numbers" :gear="gear" />
    <RoleProgressPanel game="nte" :response="snapshots?.roles" :character="roleId(role)" :editing="editing" />
    <RolePart title="战技"><RoleSkills v-if="skills.length" :skills="skills.map(skill => ({ label: displayRoleValue(skill.name), level: skill.level }))" /><p v-else class="text-muted-foreground">没有提供战技。</p></RolePart>
    <EquippedSet :suit="role.suit" :score="score" :reviewed="reviewed">
      <EquipmentScoring v-if="recommended" v-model="original" :marks="recommended" :editing="editing" />
    </EquippedSet>
    <RoleAssessment v-if="roleId(role) && !reviewed" class="mt-5" game="nte" auto-load :character-id="roleId(role)" :scope-key="scope" @assessment="value => score = value" @state="follow" />
    <p v-else-if="!roleId(role)" class="text-muted-foreground mt-5">来源没有提供角色编号，不能评分。</p>
    <RolePart title="属性">
      <Facts v-if="stats.shown.length" wide class="border-t" :rows="facts(stats.shown)" /><p v-else class="text-muted-foreground border-y py-2.5">没有提供属性。</p>
      <details v-if="stats.zero.length" class="mt-2"><summary class="text-muted-foreground cursor-pointer text-[13px]">另有 {{ stats.zero.length }} 项为 0</summary><Facts wide :rows="facts(stats.zero)" /></details></RolePart>
    <RolePart v-if="weapon" title="弧盘属性"><Facts wide class="border-t" :rows="[['品质', weapon.quality], ['突破', weapon.breakthrough_level], ...facts(list(weapon.properties))]" /></RolePart>
    <RolePart title="城区技能">
      <ul v-if="city.length" class="grid gap-x-8 border-t sm:grid-cols-2"><li v-for="(skill, index) in city" :key="index" class="flex items-center gap-3 border-b py-2"><Thumb :candidates="[nteSkillIcon(role.id, skill.name)]" :name="skill.name || '技能'" glyph class="size-8" /><span class="min-w-0 flex-1 [overflow-wrap:anywhere]">{{ displayRoleValue(skill.name) }}</span><b :class="skill.level == null && 'text-muted-foreground font-normal'">{{ skill.level == null ? '未提供' : `${skill.level} 级` }}</b></li></ul>
      <p v-else class="text-muted-foreground border-y py-2.5">没有提供城区技能。</p></RolePart>
    <RolePart title="已有的觉醒"><p class="border-y py-2.5" :class="!names.length && 'text-muted-foreground'">{{ names.length ? names.join('、') : '没有提供觉醒资料。' }}</p></RolePart>
    <Facts class="mt-5 border-t" :rows="[['羁遇累计经验', role.affinity_exp]]" />
  </div>
</template>
