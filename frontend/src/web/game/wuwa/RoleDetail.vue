<script setup>
import { computed, ref } from 'vue'
import { CheckIcon, LockIcon, SlidersHorizontalIcon } from '@lucide/vue'
import { safeUrl } from '../../../calendar.js'
import { echoBadges, echoStatFlags, gradeLabel, isNoDefault } from '../../../assessment-display.js'
import { list, value } from '../../../wuwa-display.js'
import { characterIcon } from '../../../wuwa-icons.js'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import Facts from '@/components/Facts.vue'
import Picture from '@/components/Picture.vue'
import RoleAssessment from '@/tools/RoleAssessment.vue'
import { weightSource } from '@/tools/assessment.js'
import FieldTree from './FieldTree.vue'
import GameIcon from './GameIcon.vue'
import { fieldsOf } from './fields.js'
import { attributePairs, starsText, statRows } from './roles.js'

/** A character's panel. `live`: it is the current one, so its echoes are scored at once; a record from the past only offers the tool. */
const props = defineProps({ data: { type: Object, required: true }, scopeKey: { type: String, default: '' }, live: Boolean })
const role = computed(() => props.data.role || {}), skin = computed(() => props.data.role_skin || {}), roleId = computed(() => String(role.value.role_id || ''))
const pictures = computed(() => [role.value.role_pic_url, skin.value.skin_icon, role.value.role_icon_url].map(safeUrl).concat(characterIcon(roleId.value)).filter(Boolean))
const attributes = computed(() => list(Array.isArray(props.data.role_attribute_list) ? props.data.role_attribute_list : role.value.role_attribute_list))
const weapon = computed(() => props.data.weapon_data || null), skills = computed(() => list(props.data.skill_list)), chains = computed(() => list(props.data.chain_list))
const equipped = computed(() => props.data.phantom_data?.equip_phantom_list), echoes = computed(() => list(equipped.value).filter(echo => typeof echo === 'object'))
const score = ref(null), editor = ref(null), state = ref({ loading: false, error: '', opened: false })
const badges = computed(() => echoBadges(score.value, equipped.value)), flags = computed(() => echoStatFlags(score.value, equipped.value))
const flagOf = (echo, group, row) => flags.value.get(echo)?.get(`${group}:${row.index}`)
const toggle = () => state.value.opened ? editor.value?.close() : editor.value?.open()
const lockText = chain => chain.unlocked === true ? '已解锁' : chain.unlocked === false ? '未解锁' : '解锁状态未知'
const totals = computed(() => [['声骸汇总属性', props.data.equip_phantom_attribute_list], ['声骸附加属性汇总', props.data.equip_phantom_add_prop_list]].filter(([, rows]) => rows != null))
const SHOWN = ['level', 'role', 'active_branch_id', 'role_attribute_list', 'weapon_data', 'skill_list', 'chain_list', 'phantom_data', 'equip_phantom_attribute_list', 'equip_phantom_add_prop_list', 'role_skin']
const WEAPON = ['weapon_name', 'weapon_star_level', 'weapon_effect_name', 'effect_description'], WORN = ['weapon', 'level', 'breach', 'reson_level', 'main_prop_list'], ECHOES = ['cost', 'equip_phantom_list']
const has = (data, exclude) => { const parts = fieldsOf(data, exclude); return parts.flat.length + parts.nested.length + parts.other.length > 0 }
</script>
<template>
  <div class="flex flex-col gap-7">
    <section aria-label="基本信息" class="grid items-start gap-5 sm:grid-cols-[10rem_minmax(0,1fr)]">
      <Picture :candidates="pictures" :alt="`${role.role_name || '角色'}的图片`" class="bg-muted aspect-square w-40 rounded-md object-cover object-top"><div class="bg-muted text-muted-foreground flex aspect-square w-40 items-center justify-center rounded-md text-5xl" aria-hidden="true">{{ (role.role_name || '?').slice(0, 1) }}</div></Picture>
      <div class="min-w-0"><p class="flex flex-wrap items-baseline gap-x-3"><b class="text-lg font-semibold">{{ role.role_name || '角色名称未提供' }}</b><span>等级 <b class="text-2xl font-semibold">{{ value(role.level ?? data.level) }}</b></span></p><FieldTree class="mt-1" :data="role" :exclude="['role_attribute_list', 'role_name', 'level']" /></div>
    </section>
    <section v-if="data.role_skin" aria-label="角色外观"><h3 class="mb-1 font-semibold">角色外观</h3><FieldTree :data="skin" /></section>

    <section><h3 class="font-semibold">属性</h3>
      <dl v-if="attributes.length" class="grid gap-x-8 sm:grid-cols-2"><div v-for="(row, index) in attributes" :key="index" class="flex items-center gap-2 border-b py-1.5"><dt class="text-muted-foreground flex min-w-0 flex-1 items-center gap-2"><GameIcon size="sm" dark :src="row.icon_url" :name="row.attribute_name || '属性'" />{{ row.attribute_name || '未知属性' }}</dt><dd class="font-medium">{{ value(row.attribute_value) }}</dd></div></dl>
      <p v-else class="text-muted-foreground border-b py-2">来源没有提供属性。</p>
    </section>

    <section><h3 class="font-semibold">武器</h3>
      <div v-if="weapon" class="mt-2 flex items-start gap-3"><GameIcon size="lg" :src="weapon.weapon?.weapon_icon" :name="weapon.weapon?.weapon_name || '武器'" /><div class="min-w-0 flex-1">
        <p class="font-medium">{{ weapon.weapon?.weapon_name || '名称未知' }} <span class="text-muted-foreground font-normal" role="img" :aria-label="`${value(weapon.weapon?.weapon_star_level)} 星`">{{ starsText(weapon.weapon?.weapon_star_level) }}</span></p>
        <p class="text-muted-foreground">等级 {{ value(weapon.level) }}，突破 {{ value(weapon.breach) }}，谐振 {{ value(weapon.reson_level) }}</p>
        <Facts v-if="statRows(weapon.main_prop_list).length" :rows="statRows(weapon.main_prop_list).map(row => [row.name, row.value])" />
        <details v-if="has(weapon.weapon, WEAPON) || has(weapon, WORN)" class="mt-2"><summary class="text-muted-foreground cursor-pointer">武器的其他资料</summary><div class="mt-2 flex flex-col gap-3"><FieldTree v-if="has(weapon.weapon, WEAPON)" :data="weapon.weapon" :exclude="WEAPON" /><FieldTree v-if="has(weapon, WORN)" :data="weapon" :exclude="WORN" /></div></details>
      </div></div>
      <p v-else class="text-muted-foreground border-b py-2">来源没有提供装备的武器。</p>
    </section>

    <section><h3 class="font-semibold">技能</h3>
      <ul v-if="skills.length" class="grid gap-x-8 sm:grid-cols-2"><li v-for="(entry, index) in skills" :key="index" class="flex items-center gap-3 border-b py-2"><GameIcon dark :src="entry.skill?.icon_url" :name="entry.skill?.name || '技能'" /><span class="min-w-0 flex-1"><span class="block [overflow-wrap:anywhere]">{{ entry.skill?.name || '未知技能' }}</span><span v-if="entry.skill?.type" class="text-muted-foreground text-[13px]">{{ entry.skill.type }}</span></span><span>等级 <b class="font-semibold">{{ value(entry.level) }}</b></span></li></ul>
      <p v-else class="text-muted-foreground border-b py-2">来源没有提供技能。</p>
    </section>

    <section><h3 class="font-semibold">共鸣链<span v-if="chains.length" class="text-muted-foreground ml-2 text-[13px] font-normal">已解锁 {{ chains.filter(chain => chain.unlocked === true).length }} / {{ chains.length }}</span></h3>
      <ol v-if="chains.length" class="grid gap-x-8 sm:grid-cols-2"><li v-for="(chain, index) in chains" :key="index" class="flex items-center gap-3 border-b py-2" :class="chain.unlocked !== true && 'text-muted-foreground'"><GameIcon size="sm" dark :src="chain.icon_url" :name="chain.name || '共鸣链'" :class="chain.unlocked !== true && 'opacity-50'" /><span class="min-w-0 flex-1 [overflow-wrap:anywhere]">{{ value(chain.order) }}. {{ chain.name || '名称未提供' }}</span><span class="flex shrink-0 items-center gap-1 text-[13px]"><CheckIcon v-if="chain.unlocked === true" class="text-ok size-4" aria-hidden="true" /><LockIcon v-else-if="chain.unlocked === false" class="size-3.5" aria-hidden="true" />{{ lockText(chain) }}</span></li></ol>
      <p v-else class="text-muted-foreground border-b py-2">来源没有提供共鸣链。</p>
    </section>

    <section aria-label="声骸">
      <div class="flex flex-wrap items-center justify-between gap-2"><h3 class="font-semibold">声骸<span class="text-muted-foreground ml-2 text-[13px] font-normal">总 COST {{ value(data.phantom_data?.cost) }}</span></h3><Button v-if="live" size="sm" variant="outline" :aria-expanded="state.opened" :disabled="!roleId" @click="toggle"><SlidersHorizontalIcon data-icon="inline-start" />{{ state.opened ? '收起评分设置' : '评分设置' }}</Button></div>
      <template v-if="live">
        <p v-if="state.loading" role="status" class="text-muted-foreground">正在读取评分</p>
        <p v-else-if="state.error" role="alert" class="text-destructive">评分读取失败：{{ state.error }}</p>
        <p v-else-if="isNoDefault(score)" class="text-muted-foreground">这个角色没有默认权重，填写自己的权重后显示评分。</p>
        <template v-else-if="score"><p v-if="score.status === 'scored'"><b class="text-2xl font-semibold">{{ score.value }}</b><span class="text-muted-foreground">{{ score.max_value == null ? ' 分' : ` / ${score.max_value} 分` }}</span><Badge v-if="gradeLabel(score.grade)" variant="secondary" class="ml-2">等级 {{ gradeLabel(score.grade) }}</Badge></p><p v-else>整套声骸还不能评分<template v-if="badges.size">，下面是单件的分数</template>。</p><p v-if="weightSource(score)" class="text-muted-foreground text-[13px]">{{ weightSource(score) }}。<template v-if="flags.size">蓝色词条计入评分，灰色词条不计入。</template></p></template>
      </template>
      <RoleAssessment v-if="live" ref="editor" class="bg-muted/50 my-3 rounded-md px-3.5 py-3" embedded auto-load game="wuthering_waves" :character-id="roleId" :scope-key="scopeKey" @assessment="next => score = next" @state="next => state = next" />
      <ul v-if="echoes.length" class="mt-2 border-t"><li v-for="(echo, index) in echoes" :key="index" class="border-b py-3">
        <div class="flex items-center gap-3"><GameIcon :src="echo.phantom_prop?.icon_url" :name="echo.phantom_prop?.name || '声骸'" /><div class="min-w-0 flex-1"><p class="font-medium [overflow-wrap:anywhere]">{{ echo.phantom_prop?.name || '未知声骸' }}</p><p class="text-muted-foreground text-[13px]">等级 {{ value(echo.level) }}，COST {{ value(echo.cost ?? echo.phantom_prop?.cost) }}，品质 {{ value(echo.quality) }}</p></div><p v-if="badges.get(echo)" class="text-right"><b class="text-lg font-semibold">{{ badges.get(echo).value }}</b><span class="text-muted-foreground"> / 50</span><span v-if="badges.get(echo).grade" class="block text-[13px] font-medium">等级 {{ badges.get(echo).grade }}</span></p></div>
        <div class="mt-2 grid gap-x-8 gap-y-2 sm:grid-cols-2"><div v-for="[group, title] in [['main_props', '主词条'], ['sub_props', '副词条']]" :key="group"><p class="text-muted-foreground text-[13px]">{{ title }}</p><dl v-if="statRows(echo[group]).length"><div v-for="row in statRows(echo[group])" :key="row.index" class="flex justify-between gap-3 py-0.5" :class="{ true: 'text-(--line) font-medium', false: 'text-muted-foreground' }[flagOf(echo, group, row)]"><dt>{{ row.name }}<span v-if="flagOf(echo, group, row) != null" class="sr-only">（{{ flagOf(echo, group, row) ? '计入评分' : '不计入评分' }}）</span></dt><dd>{{ row.value }}</dd></div></dl><p v-else class="text-muted-foreground">未提供</p></div></div>
        <p class="text-muted-foreground mt-2 flex items-center gap-2 text-[13px]"><GameIcon size="sm" :src="echo.fetter_detail?.icon_url" :name="echo.fetter_detail?.name || '套装'" />{{ echo.fetter_detail?.name || '套装未知' }}，套装已装备 {{ value(echo.fetter_detail?.num) }} 件</p>
      </li></ul>
      <p v-else class="text-muted-foreground mt-2 border-b py-2">来源没有提供装备的声骸。</p>
      <FieldTree v-if="has(data.phantom_data, ECHOES)" class="mt-2" :data="data.phantom_data" :exclude="ECHOES" />
      <RoleAssessment v-if="!live" class="mt-4" game="wuthering_waves" :character-id="roleId" :scope-key="scopeKey" />
    </section>

    <details v-if="totals.length"><summary class="cursor-pointer font-medium">声骸属性汇总</summary><section v-for="[title, rows] in totals" :key="title" class="mt-3"><h4 class="text-muted-foreground">{{ title }}</h4><Facts v-if="attributePairs(rows)" :rows="attributePairs(rows)" wide /><FieldTree v-else :data="rows" /></section></details>
    <section v-if="has(data, SHOWN)" aria-label="其他资料"><h3 class="mb-1 font-semibold">其他资料</h3><FieldTree :data="data" :exclude="SHOWN" /></section>
  </div>
</template>
