<script setup>
import { computed, ref } from 'vue'
import { equipmentMarks } from '../../../equipment-marks.js'
import EquipmentScoring from '@/components/EquipmentScoring.vue'
import StatWeight from '@/components/StatWeight.vue'
import EquipmentSummary from '@/components/EquipmentSummary.vue'
import { CheckIcon, LockIcon, SlidersHorizontalIcon } from '@lucide/vue'
import { safeUrl } from '../../../calendar.js'
import { echoBadges, echoStatFlags, gradeLabel, isNoDefault } from '../../../assessment-display.js'
import { list, value } from '../../../wuwa-display.js'
import { characterIcon } from '../../../wuwa-icons.js'
import { Button } from '@/components/ui/button'
import Facts from '@/components/Facts.vue'
import Picture from '@/components/Picture.vue'
import RolePart from '@/components/RolePart.vue'
import RoleSkills from '@/components/RoleSkills.vue'
import RoleAssessment from '@/tools/RoleAssessment.vue'
import { weightSource } from '@/tools/assessment.js'
import FieldTree from './FieldTree.vue'
import GameIcon from './GameIcon.vue'
import PanelHead from './PanelHead.vue'
import { fieldsOf } from './fields.js'
import { attributePairs, starsText, statRows } from './roles.js'

/** A character's panel. `live`: it is the current one, so its echoes are scored at once and RoleSheet.vue shows its name and first figures; a record from the past shows them here and only offers the tool. */
const props = defineProps({ data: { type: Object, required: true }, scopeKey: { type: String, default: '' }, live: Boolean, marks: Array })
const emit = defineEmits(['editing'])
const role = computed(() => props.data.role || {}), skin = computed(() => props.data.role_skin || {}), roleId = computed(() => String(role.value.role_id || ''))
const pictures = computed(() => [role.value.role_pic_url, skin.value.skin_icon, role.value.role_icon_url].map(safeUrl).concat(characterIcon(roleId.value)).filter(Boolean))
const attributes = computed(() => list(Array.isArray(props.data.role_attribute_list) ? props.data.role_attribute_list : role.value.role_attribute_list))
const weapon = computed(() => props.data.weapon_data || null), skills = computed(() => list(props.data.skill_list)), chains = computed(() => list(props.data.chain_list))
const rings = computed(() => skills.value.map(entry => ({ label: entry.skill?.type || entry.skill?.name || '未知技能', level: entry.level })))
const equipped = computed(() => props.data.phantom_data?.equip_phantom_list), echoes = computed(() => list(equipped.value).filter(echo => typeof echo === 'object'))
const score = ref(null), editor = ref(null), state = ref({ loading: false, error: '', opened: false }), unfolded = ref(false)
const original = ref(false)
const recommended = computed(() => props.live ? equipmentMarks('wuthering_waves', props.marks, equipped.value) : null)
const reviewed = computed(() => original.value ? null : recommended.value)
const badges = computed(() => reviewed.value ?? echoBadges(score.value, equipped.value))
const flags = computed(() => reviewed.value ? new Map() : echoStatFlags(score.value, equipped.value))
const toneOf = (echo, group, row) => group === 'sub_props' ? reviewed.value?.get(echo)?.tones[row.index] : ''
function echoFacts(echo) {
  return [echo.fetter_detail?.name,
    echo.fetter_detail?.num != null && `已装备 ${value(echo.fetter_detail.num)} 件`,
    echo.level != null && `等级 ${value(echo.level)}`,
    echo.quality != null && `品质 ${value(echo.quality)}`].filter(Boolean).join('，')
}
const flagOf = (echo, group, row) => flags.value.get(echo)?.get(`${group}:${row.index}`)
const toggle = () => state.value.opened ? editor.value?.close() : editor.value?.open()
const follow = next => {
  if (next.opened) original.value = true
  if (next.opened !== state.value.opened) emit('editing', next.opened)
  state.value = next
}
const lockText = chain => chain.unlocked === true ? '已解锁' : chain.unlocked === false ? '未解锁' : '解锁状态未知'
const totals = computed(() => [['声骸汇总属性', props.data.equip_phantom_attribute_list], ['声骸附加属性汇总', props.data.equip_phantom_add_prop_list]].filter(([, rows]) => rows != null))
const SHOWN = ['level', 'role', 'active_branch_id', 'role_attribute_list', 'weapon_data', 'skill_list', 'chain_list', 'phantom_data', 'equip_phantom_attribute_list', 'equip_phantom_add_prop_list', 'role_skin']
const WEAPON = ['weapon_name', 'weapon_star_level', 'weapon_effect_name', 'effect_description'], WORN = ['weapon', 'level', 'breach', 'reson_level', 'main_prop_list'], ECHOES = ['cost', 'equip_phantom_list']
// The tag, the name and the first figures already say these.
const ROLE = ['role_attribute_list', 'role_name', 'level', 'chain_unlock_num', ...(props.live ? ['attribute_name', 'star_level'] : [])]
const has = (data, exclude) => { const parts = fieldsOf(data, exclude); return parts.flat.length + parts.nested.length + parts.other.length > 0 }
</script>
<template>
  <div>
    <template v-if="!live"><p class="flex items-center gap-3"><Picture :candidates="pictures" class="bg-muted size-14 rounded-md object-cover object-top" /><b class="title text-2xl [overflow-wrap:anywhere]">{{ role.role_name || '角色名称未提供' }}</b></p><PanelHead class="mt-4" :data="data" /></template>

    <RolePart title="技能"><RoleSkills v-if="rings.length" :skills="rings" /><p v-else class="text-muted-foreground">来源没有提供技能。</p></RolePart>

    <RolePart title="声骸" :note="`总 COST ${value(data.phantom_data?.cost)}`">
      <template #actions><Button v-if="echoes.length" size="sm" variant="ghost" :aria-expanded="unfolded" @click="unfolded = !unfolded">{{ unfolded ? '收起词条' : '展开词条' }}</Button><Button v-if="live && !reviewed" size="sm" variant="ghost" :aria-expanded="state.opened" :disabled="!roleId" @click="toggle"><SlidersHorizontalIcon data-icon="inline-start" />{{ state.opened ? '收起评分设置' : '评分设置' }}</Button></template>
      <EquipmentScoring v-if="recommended" v-model="original" :marks="recommended" :editing="state.opened" />
      <template v-if="live && !reviewed">
        <p v-if="state.loading" role="status" class="text-muted-foreground text-[13px]">正在读取评分</p>
        <p v-else-if="state.error" role="alert" class="text-destructive">评分读取失败：{{ state.error }}</p>
        <p v-else-if="isNoDefault(score)" class="text-muted-foreground text-[13px]">这个角色没有默认权重，填写自己的权重后显示评分。</p>
        <p v-else-if="score?.status === 'scored'" class="flex flex-wrap items-baseline gap-x-2 pb-1">整套评分 <b class="num text-2xl leading-none text-(--line-text)">{{ score.value }}</b><span class="text-muted-foreground">{{ score.max_value == null ? '分' : `/ ${score.max_value} 分` }}</span><b v-if="gradeLabel(score.grade)">{{ gradeLabel(score.grade) }} 级</b></p>
        <p v-else-if="score" class="text-muted-foreground pb-1 text-[13px]">整套声骸还不能评分<template v-if="badges.size">，下面是单件的分数</template>。</p>
      </template>
      <RoleAssessment v-if="live && !reviewed" ref="editor" class="bg-muted/50 my-3 rounded-md border px-3.5 py-3" embedded auto-load game="wuthering_waves" :character-id="roleId" :scope-key="scopeKey" @assessment="next => score = next" @state="follow" />
      <ul v-if="echoes.length" class="border-t"><li v-for="(echo, index) in echoes" :key="index" class="border-b"><details class="group/echo" :open="unfolded">
        <EquipmentSummary :badge="badges.get(echo)" echo>
          <template #icon><GameIcon size="sm" :src="echo.phantom_prop?.icon_url" :name="echo.phantom_prop?.name || '声骸'" /></template>
          {{ echo.phantom_prop?.name || '声骸' }} <span class="ml-1 inline-block text-[13px] whitespace-nowrap">COST {{ value(echo.cost ?? echo.phantom_prop?.cost) }}</span>
          <template v-if="statRows(echo.main_props).length" #main>{{ statRows(echo.main_props)[0].name }} {{ statRows(echo.main_props)[0].value }}</template>
        </EquipmentSummary>
        <div class="pb-3 sm:pl-8.5">
          <p v-if="reviewed?.get(echo)?.advice" class="text-(--line-text) mb-1 text-[13px]">{{ reviewed.get(echo).advice }}</p>
          <div class="grid gap-x-8 gap-y-2 sm:grid-cols-2"><div v-for="[group, title] in [['main_props', '主词条'], ['sub_props', '副词条']]" :key="group"><p class="text-muted-foreground text-[13px]">{{ title }}</p><dl v-if="statRows(echo[group]).length"><div v-for="row in statRows(echo[group])" :key="row.index" class="flex justify-between gap-3 py-0.5" :class="{ true: 'font-bold text-(--line-text)', false: 'text-muted-foreground' }[flagOf(echo, group, row)]"><dt><StatWeight :tone="toneOf(echo, group, row)" />{{ row.name }}<span v-if="flagOf(echo, group, row) != null" class="sr-only">（{{ flagOf(echo, group, row) ? '计入评分' : '不计入评分' }}）</span></dt><dd>{{ row.value }}</dd></div></dl><p v-else class="text-muted-foreground">未提供</p></div></div>
          <p v-if="echoFacts(echo)" class="text-muted-foreground mt-1.5 flex items-center gap-2 text-[13px]"><GameIcon v-if="echo.fetter_detail?.name" size="sm" :src="echo.fetter_detail?.icon_url" :name="echo.fetter_detail.name" />{{ echoFacts(echo) }}</p></div>
      </details></li></ul>
      <p v-else class="text-muted-foreground border-y py-2">来源没有提供装备的声骸。</p>
      <p v-if="live && !reviewed && score && !isNoDefault(score) && weightSource(score)" class="text-muted-foreground mt-2 text-[13px]">{{ weightSource(score) }}。<template v-if="flags.size">展开后，加粗的词条计入评分。</template></p>
      <RoleAssessment v-if="!live" class="mt-4" game="wuthering_waves" :character-id="roleId" :scope-key="scopeKey" />
    </RolePart>

    <RolePart title="属性">
      <dl v-if="attributes.length" class="grid gap-x-8 border-t sm:grid-cols-2"><div v-for="(row, index) in attributes" :key="index" class="flex min-h-10 items-center justify-between gap-3 border-b"><dt class="text-muted-foreground flex min-w-0 items-center gap-2"><GameIcon v-if="row.icon_url" size="sm" dark :src="row.icon_url" :name="row.attribute_name || '属性'" />{{ row.attribute_name || '未知属性' }}</dt><dd class="font-bold">{{ value(row.attribute_value) }}</dd></div></dl>
      <p v-else class="text-muted-foreground border-y py-2">来源没有提供属性。</p>
    </RolePart>

    <RolePart v-if="weapon" title="武器属性"><dl class="grid gap-x-8 border-t sm:grid-cols-2"><div v-for="[label, text] in [['稀有度', starsText(weapon.weapon?.weapon_star_level)], ['突破', value(weapon.breach)], ...statRows(weapon.main_prop_list).map(row => [row.name, row.value])]" :key="label" class="flex min-h-10 items-center justify-between gap-3 border-b"><dt class="text-muted-foreground">{{ label }}</dt><dd class="font-bold">{{ text }}</dd></div></dl></RolePart>

    <RolePart title="共鸣链" :note="chains.length ? `已解锁 ${chains.filter(chain => chain.unlocked === true).length} / ${chains.length}` : ''">
      <ol v-if="chains.length" class="grid gap-x-8 border-t sm:grid-cols-2"><li v-for="(chain, index) in chains" :key="index" class="flex min-h-11 items-center gap-2.5 border-b py-1.5" :class="chain.unlocked !== true && 'text-muted-foreground'"><GameIcon size="sm" dark :src="chain.icon_url" :name="chain.name || '共鸣链'" :class="chain.unlocked !== true && 'opacity-50'" /><span class="min-w-0 flex-1 [overflow-wrap:anywhere]">{{ value(chain.order) }}. {{ chain.name || '名称未提供' }}</span><CheckIcon v-if="chain.unlocked === true" class="text-ok size-4 shrink-0" aria-hidden="true" /><LockIcon v-else-if="chain.unlocked === false" class="size-3.5 shrink-0" aria-hidden="true" /><span :class="chain.unlocked == null ? 'text-[13px]' : 'sr-only'">{{ lockText(chain) }}</span></li></ol>
      <p v-else class="text-muted-foreground border-y py-2">来源没有提供共鸣链。</p>
    </RolePart>

    <details class="mt-6 border-t pt-3"><summary class="cursor-pointer font-medium">更多资料</summary>
      <RolePart v-if="has(role, ROLE)" title="角色"><FieldTree :data="role" :exclude="ROLE" /></RolePart>
      <RolePart v-if="skills.length" title="技能名称"><ul class="grid gap-x-8 sm:grid-cols-2"><li v-for="(entry, index) in skills" :key="index" class="flex items-center gap-2.5 border-b py-1.5"><GameIcon size="sm" dark :src="entry.skill?.icon_url" :name="entry.skill?.name || '技能'" /><span class="text-muted-foreground text-[13px]">{{ entry.skill?.type || '类型未知' }}</span><span class="min-w-0 flex-1 text-right [overflow-wrap:anywhere]">{{ entry.skill?.name || '名称未知' }}</span></li></ul></RolePart>
      <RolePart v-for="[title, rows] in totals" :key="title" :title="title"><Facts v-if="attributePairs(rows)" :rows="attributePairs(rows)" wide /><FieldTree v-else :data="rows" /></RolePart>
      <RolePart v-if="has(data.phantom_data, ECHOES)" title="声骸的其他资料"><FieldTree :data="data.phantom_data" :exclude="ECHOES" /></RolePart>
      <RolePart v-if="has(weapon?.weapon, WEAPON) || has(weapon, WORN)" title="武器的其他资料"><FieldTree v-if="has(weapon.weapon, WEAPON)" :data="weapon.weapon" :exclude="WEAPON" /><FieldTree v-if="has(weapon, WORN)" :data="weapon" :exclude="WORN" /></RolePart>
      <RolePart v-if="data.role_skin" title="角色外观"><FieldTree :data="skin" /></RolePart>
      <RolePart v-if="has(data, SHOWN)" title="其他资料"><FieldTree :data="data" :exclude="SHOWN" /></RolePart>
    </details>
  </div>
</template>
