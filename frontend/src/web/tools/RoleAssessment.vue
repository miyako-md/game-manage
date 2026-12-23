<script setup>
import { onBeforeUnmount, reactive, ref, useId, watch } from 'vue'
import { createReusableTemplate } from '@vueuse/core'
import { ChevronDownIcon, PlusIcon, SlidersHorizontalIcon, Trash2Icon, XIcon } from '@lucide/vue'
import { gradeLabel, isDefaultScore } from '../../assessment-display.js'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Checkbox } from '@/components/ui/checkbox'
import { Field, FieldLabel } from '@/components/ui/field'
import { Input } from '@/components/ui/input'
import { Select, SelectContent, SelectGroup, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Spinner } from '@/components/ui/spinner'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { Textarea } from '@/components/ui/textarea'
import Notice from '@/components/Notice.vue'
import { confirm } from '@/app/confirm.js'
import { readAt } from '@/app/format.js'
import { useWorkspace } from '@/app/workspace.js'
import { KIND_NAMES, SOURCE_NAMES, STAT_NAMES, UNIT_NAMES, isDecimal, lacksDefault, reasonText, scoredItems, statusText, useAssessment, weightSource } from './assessment.js'

/**
 * Scores the equipment of one character by the reader's own weights (or the built-in, unofficial ones).
 * autoLoad: read the score of the equipped set at once; leave it out for records from the past.
 * embedded: the host shows the score itself, and this is only the editor, between the host's open() and close().
 */
defineOptions({ inheritAttrs: false })
const props = defineProps({ game: { type: String, required: true }, characterId: { type: String, default: '' }, scopeKey: { type: [String, Object], default: '' }, autoLoad: Boolean, embedded: Boolean })
const emit = defineEmits(['assessment', 'state'])
const tool = reactive(useAssessment(props, emit))
defineExpose({ open: tool.open, close: tool.close })
onBeforeUnmount(useWorkspace().guard(() => tool.opened && tool.modelChanged))

const id = useId(), nte = () => props.game === 'nte'
const tab = ref('weights'), newStat = ref(''), newQuality = ref(''), editing = ref(''), referencesOpen = ref(false)
watch(() => tool.opened, () => { tab.value = 'weights'; editing.value = ''; newStat.value = newQuality.value = ''; referencesOpen.value = false })
const options = names => Object.entries(names).map(([value, label]) => ({ value, label }))
const UNITS = options(UNIT_NAMES), PLAIN_UNITS = UNITS.filter(unit => unit.value !== 'percent_points'), ROLES = [{ value: 'main', label: '主词条' }, { value: 'sub', label: '副词条' }], KINDS = ['drive', 'cartridge'].map(value => ({ value, label: KIND_NAMES[value] }))
const unusedStats = () => options(STAT_NAMES).filter(stat => !tool.weights.some(row => row.canonical_id === stat.value))
function addWeight() { tool.addWeight(newStat.value.trim()); newStat.value = '' }
function addQuality() { if (newQuality.value.trim()) tool.setQuality(newQuality.value.trim(), ''); newQuality.value = '' }
function describe(item) {
  const count = tool.statsOf(item).length
  return [KIND_NAMES[nte() ? item.nte?.kind : item.kind] || '类型未提供', item.cost != null && `COST ${item.cost}`, item.source_group && `来源分组 ${item.source_group}`, `${count} 个词条`, (nte() ? item.nte?.substats_complete : item.stats_complete) === true ? '已核对完整' : '还没有核对完整'].filter(Boolean).join('，')
}
async function removeConfig(row) { if (await confirm({ title: `删除配置“${row.data.name}”？`, text: '删除后不能恢复。', action: '删除' })) tool.removeConfig(row.id) }
async function restoreDefault() { if (await confirm({ title: '恢复默认权重？', text: '会删除你为这个角色保存的权重，保存过的配置还在。', action: '恢复默认' })) tool.restoreDefault() }
const [DefinePick, Pick] = createReusableTemplate(), [DefineScore, Score] = createReusableTemplate()
</script>
<template>
  <!-- One menu. `none` names the choice that leaves the value unknown. -->
  <DefinePick v-slot="{ label, value, choices, change, disabled, none }">
    <Select :model-value="value || (none ? 'none' : '')" :disabled="disabled" @update:model-value="next => change(next === 'none' ? '' : next)">
      <SelectTrigger size="sm" class="w-full min-w-0" :aria-label="label"><SelectValue placeholder="请选择" /></SelectTrigger>
      <SelectContent><SelectGroup><SelectItem v-if="none" value="none">{{ none }}</SelectItem><SelectItem v-for="row in choices" :key="row.value" :value="row.value">{{ row.label }}</SelectItem></SelectGroup></SelectContent>
    </Select>
  </DefinePick>
  <DefineScore v-slot="{ score }">
    <p v-if="lacksDefault(game, score)">这个角色没有默认权重。填写你自己的权重后就能评分。</p>
    <template v-else>
      <p class="flex flex-wrap items-baseline gap-x-3 gap-y-1"><span v-if="score.status === 'scored'"><b class="num text-[2rem] leading-none text-(--line-text)">{{ score.value ?? '—' }}</b><span class="text-muted-foreground">{{ score.max_value == null ? ' 分' : ` / ${score.max_value} 分` }}</span></span><b v-else class="text-base font-semibold">{{ statusText(score.status) }}</b><Badge v-if="gradeLabel(score.grade)" variant="secondary">等级 {{ gradeLabel(score.grade) }}</Badge></p>
      <p v-if="score.reason">{{ reasonText(score.reason) }}。</p>
      <p v-if="score.partial">只有部分装备可以评分，已知小计 {{ score.partial_known_total }}。整套装备还没有总分。</p>
      <p v-if="weightSource(score)" class="text-muted-foreground text-[13px]">{{ weightSource(score) }}。</p>
      <details class="mt-2"><summary class="cursor-pointer font-medium">每件装备和每个词条的得分</summary>
        <ul v-if="score.item_results?.length" class="mt-2 grid gap-x-8 sm:grid-cols-2"><li v-for="item in scoredItems(score, tool.statNames)" :key="item.id" class="flex justify-between gap-3 border-b py-1.5"><span class="text-muted-foreground shrink-0">{{ item.name }}</span><span class="text-right"><template v-if="item.status === 'scored'"><b class="font-semibold">{{ item.value }}</b><span class="text-muted-foreground">{{ item.max_value == null ? '' : ` / ${item.max_value}` }}</span> {{ gradeLabel(item.grade) }}</template><span v-else class="text-muted-foreground">{{ [statusText(item.status), reasonText(item.reason)].filter(Boolean).join('：') }}</span></span></li></ul>
        <div v-for="item in scoredItems(score, tool.statNames).filter(row => row.rows.length)" :key="item.id" class="mt-3"><h5 class="font-medium">{{ item.name }}</h5>
          <table class="w-full"><thead class="text-muted-foreground text-left text-[13px]"><tr><th scope="col" class="font-normal">词条</th><th scope="col" class="text-right font-normal">数值</th><th scope="col" class="w-24 text-right font-normal">得分</th></tr></thead><tbody><tr v-for="(row, index) in item.rows" :key="index" class="border-b align-top"><th scope="row" class="py-1.5 pr-2 text-left font-normal [overflow-wrap:anywhere]">{{ row.name }}<span class="text-muted-foreground block text-[13px]">{{ [row.role, row.factors].filter(Boolean).join('，') }}</span></th><td class="py-1.5 text-right">{{ row.value }}</td><td class="py-1.5 text-right [overflow-wrap:anywhere]">{{ row.points }}</td></tr></tbody></table>
        </div>
        <p class="text-muted-foreground mt-3 text-[13px] [overflow-wrap:anywhere]">模型 {{ score.model_version || '未提供' }}，权重 {{ score.weight_version || '未提供' }}，来源是{{ SOURCE_NAMES[score.origin || score.source] || score.source || '未提供' }}。公式 {{ score.formula || '未提供' }}：{{ score.formula_text || '来源没有提供说明。' }}<template v-if="Number(score.rounding_adjustment)">最后的舍入调整是 {{ score.rounding_adjustment }}。</template></p>
      </details>
    </template>
  </DefineScore>

  <section v-if="!embedded || tool.opened" v-bind="$attrs" :class="'line-' + game" class="flex min-w-0 flex-col gap-3" aria-label="装备评分">
    <div v-if="!embedded" class="flex flex-wrap items-center justify-between gap-2"><h3 class="text-muted-foreground text-[13.5px] font-bold">{{ isDefaultScore(tool.equipped) && !tool.opened ? '默认评分，非官方' : '个人评分' }}</h3><Button v-if="!tool.opened" size="sm" variant="outline" :disabled="!characterId" @click="tool.open()"><SlidersHorizontalIcon data-icon="inline-start" />调整权重或对比配置</Button></div>
    <template v-if="!tool.opened">
      <p v-if="tool.loading" role="status" class="text-muted-foreground flex items-center gap-2"><Spinner />正在读取当前装备的评分</p>
      <Notice v-else-if="tool.loadError" tone="error">{{ tool.loadError }}<template #action><Button size="sm" variant="outline" @click="tool.loadEquipped()">重新读取</Button></template></Notice>
      <div v-else-if="tool.equipped"><Score :score="tool.equipped" /></div>
    </template>
    <template v-else>
      <div class="flex items-center justify-between gap-2"><h3 v-if="embedded" class="font-semibold">评分设置</h3><p v-else class="text-muted-foreground text-[13px]">只影响你自己看到的评分。</p><Button v-if="!embedded" size="sm" variant="ghost" @click="tool.close()"><XIcon data-icon="inline-start" />收起</Button></div>
      <Notice v-if="tool.error" tone="error">{{ tool.error }}</Notice>
      <Tabs v-model="tab" class="gap-4">
        <TabsList aria-label="评分设置的步骤" class="max-w-full"><TabsTrigger value="weights" class="px-3">权重</TabsTrigger><TabsTrigger value="items" class="px-3">装备与评分</TabsTrigger><TabsTrigger value="compare" class="px-3">对比</TabsTrigger><TabsTrigger value="json" class="px-3">高级</TabsTrigger></TabsList>

        <TabsContent value="weights" class="flex flex-col gap-4">
          <template v-if="tool.echoWeights">
            <p>现在用的是声骸公式：单件满分 50，整套满分 250，主词条按 COST 取权重。这张表可以在“高级”里修改。</p>
            <table class="w-full text-right"><caption class="sr-only">每个词条的权重</caption><thead class="text-muted-foreground text-[13px]"><tr class="border-b"><th scope="col" class="py-1.5 text-left font-normal">词条</th><th scope="col" class="font-normal">副词条</th><th v-for="cost in [4, 3, 1]" :key="cost" scope="col" class="font-normal">{{ cost }} COST</th></tr></thead><tbody><tr v-for="row in tool.echoWeights" :key="row.id" class="border-b"><th scope="row" class="py-1.5 text-left font-normal">{{ row.name }}</th><td>{{ row.sub ?? '—' }}</td><td v-for="(value, index) in row.main" :key="index">{{ value ?? '—' }}</td></tr></tbody></table>
            <p class="text-muted-foreground text-[13px]">也可以给每个词条填一个自己的权重，按“规范值乘以权重”相加。这种算法没有满分和等级。</p>
            <Button size="sm" variant="outline" class="self-start" :disabled="tool.busy" @click="tool.useOwnWeights()">改用自己的权重</Button>
          </template>
          <template v-else>
            <ul v-if="tool.weights.length">
              <li v-for="row in tool.weights" :key="row.canonical_id" class="grid items-center gap-x-3 gap-y-2 border-b py-2" :class="nte() ? 'grid-cols-2 sm:grid-cols-[minmax(0,1.3fr)_minmax(0,1fr)_minmax(0,1fr)_minmax(0,1fr)_auto]' : 'grid-cols-[minmax(0,1fr)_7rem_auto]'">
                <span v-if="!nte()">{{ row.label }}</span>
                <template v-else><Input :model-value="row.label" :aria-label="`${row.canonical_id} 的显示名称`" @change="event => tool.setCatalog(row.canonical_id, 'label', event.target.value)" /><Pick :label="`${row.label} 的单位`" :value="row.unit" :choices="PLAIN_UNITS" :change="value => tool.setCatalog(row.canonical_id, 'unit', value)" /></template>
                <div class="flex items-center gap-2"><Checkbox v-if="nte()" :model-value="row.sub" :aria-label="`${row.label} 可以是副词条`" @update:model-value="value => tool.setCatalog(row.canonical_id, 'sub', value)" /><Input inputmode="decimal" :model-value="String(tool.weightOf(row.canonical_id))" :placeholder="nte() ? '副词条' : '未填写'" :aria-label="nte() ? `${row.label} 的副词条权重` : `${row.label} 的权重`" :aria-invalid="!isDecimal(tool.weightOf(row.canonical_id)) || undefined" @update:model-value="value => tool.setWeight(row.canonical_id, value)" /></div>
                <div v-if="nte()" class="flex items-center gap-2"><Checkbox :model-value="row.main" :aria-label="`${row.label} 可以是主词条`" @update:model-value="value => tool.setCatalog(row.canonical_id, 'main', value)" /><Input inputmode="decimal" :model-value="String(tool.weightOf(row.canonical_id, 'mainstat'))" placeholder="主词条" :aria-label="`${row.label} 的主词条权重`" :aria-invalid="!isDecimal(tool.weightOf(row.canonical_id, 'mainstat')) || undefined" @update:model-value="value => tool.setWeight(row.canonical_id, value, 'mainstat')" /></div>
                <Button variant="ghost" size="icon-sm" class="pointer-coarse:size-11" :class="nte() && 'max-sm:col-span-2 max-sm:justify-self-end'" :aria-label="`移除 ${row.label}`" @click="tool.removeWeight(row.canonical_id)"><Trash2Icon /></Button>
              </li>
            </ul>
            <p v-else class="text-muted-foreground">还没有权重。添加你看重的词条，再填一个 0 到 100 的数。</p>
            <form class="flex flex-wrap items-end gap-2" @submit.prevent="addWeight"><Field class="max-w-64 min-w-40 flex-1"><FieldLabel :for="id + 'stat'">添加词条</FieldLabel><Input v-if="nte()" :id="id + 'stat'" v-model="newStat" placeholder="来源里的词条标识" /><Pick v-else label="要添加的词条" :value="newStat" :choices="unusedStats()" :change="value => newStat = value" /></Field><Button type="submit" size="sm" variant="outline" :disabled="!newStat.trim()"><PlusIcon data-icon="inline-start" />添加</Button></form>
            <template v-if="nte()">
              <p class="text-muted-foreground text-[13px]">勾选表示这个词条可以出现在副词条或主词条，右边是对应的权重。</p>
              <section><h4 class="font-medium">品质因子</h4>
                <ul><li v-for="[key, factor] in tool.qualities" :key="key" class="grid grid-cols-[minmax(0,1fr)_7rem_auto] items-center gap-3 border-b py-2"><span class="[overflow-wrap:anywhere]">{{ key }}</span><Input inputmode="decimal" :model-value="String(factor)" :aria-label="`${key} 的因子`" :aria-invalid="!isDecimal(factor) || undefined" @update:model-value="value => tool.setQuality(key, value)" /><Button variant="ghost" size="icon-sm" class="pointer-coarse:size-11" :aria-label="`移除品质 ${key}`" @click="tool.removeQuality(key)"><Trash2Icon /></Button></li></ul>
                <form class="mt-2 flex flex-wrap items-end gap-2" @submit.prevent="addQuality"><Field class="max-w-64 min-w-40 flex-1"><FieldLabel :for="id + 'quality'">添加品质</FieldLabel><Input :id="id + 'quality'" v-model="newQuality" placeholder="来源里的品质标识" /></Field><Button type="submit" size="sm" variant="outline" :disabled="!newQuality.trim()"><PlusIcon data-icon="inline-start" />添加</Button></form>
              </section>
              <section><Button variant="ghost" size="sm" class="px-0" :aria-expanded="referencesOpen" @click="referencesOpen = !referencesOpen"><ChevronDownIcon data-icon="inline-start" class="transition-transform" :class="!referencesOpen && '-rotate-90'" />卡带主词条的满级参考值（{{ tool.references.length }}）</Button>
                <template v-if="referencesOpen"><ul><li v-for="(row, index) in tool.references" :key="index" class="grid grid-cols-2 items-center gap-2 border-b py-2 sm:grid-cols-[minmax(0,1.3fr)_5rem_minmax(0,1fr)_minmax(0,1fr)_auto]"><Pick :label="`参考 ${index + 1} 的词条`" :value="row.canonical_id" none="请选择词条" :choices="tool.statOptions" :change="value => tool.setReference(index, 'canonical_id', value)" /><Input inputmode="decimal" :model-value="String(row.value)" placeholder="参考值" :aria-label="`参考 ${index + 1} 的数值`" @update:model-value="value => tool.setReference(index, 'value', value)" /><Pick :label="`参考 ${index + 1} 的单位`" :value="row.unit" :choices="PLAIN_UNITS" :change="value => tool.setReference(index, 'unit', value)" /><Input :model-value="row.context?.scope ?? ''" placeholder="适用范围，可不填" :aria-label="`参考 ${index + 1} 的适用范围`" @update:model-value="value => tool.setReference(index, 'scope', value)" /><Button variant="ghost" size="icon-sm" class="pointer-coarse:size-11 max-sm:col-span-2 max-sm:justify-self-end" :aria-label="`移除参考 ${index + 1}`" @click="tool.removeReference(index)"><Trash2Icon /></Button></li></ul><Button size="sm" variant="outline" class="mt-2" @click="tool.addReference()"><PlusIcon data-icon="inline-start" />添加参考值</Button></template>
              </section>
            </template>
          </template>
          <Field class="max-w-64"><FieldLabel :for="id + 'version'">模型版本</FieldLabel><Input :id="id + 'version'" :model-value="tool.model.version ?? ''" @update:model-value="value => tool.setVersion(value)" /></Field>
          <div class="flex flex-wrap items-center gap-2"><Button size="sm" :disabled="tool.busy" @click="tool.saveModel()">保存权重</Button><Button v-if="tool.userModel" size="sm" variant="outline" :disabled="tool.busy" @click="restoreDefault">恢复默认</Button><span v-if="tool.modelChanged" class="text-muted-foreground text-[13px]">有改动，保存后才会用于评分。</span></div>
          <details><summary class="cursor-pointer font-medium">公式和单位</summary>
            <p v-if="!nte()" class="text-muted-foreground mt-2 text-[13px]">自己的权重按“规范值 × 权重”相加。攻击、生命和防御可以是平值。百分比按比例换算，10% 记作 0.1。填了权重的词条如果没有数值，这套装备就无法评分。</p>
            <p v-else class="text-muted-foreground mt-2 text-[13px]">D 是最高四项正副词条权重之和。驱动副词条得分为 10 × 面积 × 品质因子 × 权重 ÷ D，卡带副词条为 100 × 品质因子 × 权重 ÷ D，卡带主词条为 50 × 主词条权重 × 当前值 ÷ 参考值。装备要写明类型、品质、面积（驱动）和完整的副词条，卡带还要有主词条。来源分组 core 和 pie 不代表装备类型。不知道的品质和面积请留空，不要猜。</p>
            <p class="text-muted-foreground mt-1 text-[13px]">数值填普通小数，例如 0.5。改了权重以后，两套配置都会按新权重重新计算。</p>
          </details>
        </TabsContent>

        <TabsContent value="items" class="flex flex-col gap-4">
          <div class="flex flex-wrap gap-2"><Button size="sm" variant="outline" :disabled="tool.busy" @click="tool.useEquipped()">导入已同步的装备</Button><Button size="sm" variant="outline" @click="editing = tool.addItem()"><PlusIcon data-icon="inline-start" />添加装备</Button></div>
          <p v-if="tool.observedAt" class="text-muted-foreground text-[13px]">装备数据读取于 {{ readAt(tool.observedAt, Date.now()) }}。</p>
          <p v-if="!tool.items.length" class="text-muted-foreground border-b pb-4">还没有装备。导入已同步的装备，或者自己添加，用来试算没有获得的装备。</p>
          <ul v-else class="border-t"><li v-for="(item, index) in tool.items" :key="item.id" class="border-b py-2">
            <div class="flex items-center gap-2"><button type="button" class="focus-visible:ring-ring/50 flex min-h-9 min-w-0 flex-1 items-center gap-2 rounded-sm text-left outline-none focus-visible:ring-3 pointer-coarse:min-h-11" :aria-expanded="editing === item.id" @click="editing = editing === item.id ? '' : item.id"><ChevronDownIcon class="size-4 shrink-0 transition-transform" :class="editing !== item.id && '-rotate-90'" aria-hidden="true" /><span class="min-w-0"><span class="font-medium">装备 {{ index + 1 }}</span><span class="text-muted-foreground block text-[13px]">{{ describe(item) }}</span></span></button><Button variant="ghost" size="icon-sm" class="pointer-coarse:size-11" :aria-label="`移除装备 ${index + 1}`" @click="tool.removeItem(index)"><Trash2Icon /></Button></div>
            <div v-if="editing === item.id" class="flex flex-col gap-3 py-3 sm:pl-6">
              <div v-if="nte()" class="grid gap-3 sm:grid-cols-3">
                <Field><FieldLabel as="span">装备类型</FieldLabel><Pick :label="`装备 ${index + 1} 的类型`" :value="item.nte?.kind" none="未提供" :choices="KINDS" :change="value => tool.setItem(index, 'kind', value)" /></Field>
                <Field><FieldLabel as="span">品质</FieldLabel><Pick :label="`装备 ${index + 1} 的品质`" :value="item.nte?.quality" none="未提供" :disabled="!item.nte" :choices="tool.qualities.map(([value]) => ({ value, label: value }))" :change="value => tool.setItem(index, 'quality', value || null)" /></Field>
                <Field v-if="item.nte?.kind === 'drive'"><FieldLabel :for="`${id}area${index}`">驱动面积</FieldLabel><Input :id="`${id}area${index}`" inputmode="numeric" placeholder="未提供" :model-value="item.nte.area ?? ''" @update:model-value="value => tool.setItem(index, 'area', value || null)" /></Field>
              </div>
              <ul v-if="tool.statsOf(item).length"><li v-for="(stat, row) in tool.statsOf(item)" :key="stat.observation_id || row" class="grid grid-cols-[minmax(0,1fr)_minmax(0,1fr)_auto] items-center gap-2 border-b py-2" :class="nte() ? 'sm:grid-cols-[minmax(0,1.4fr)_6rem_minmax(0,1fr)_auto]' : 'sm:grid-cols-[minmax(0,1.4fr)_6rem_5rem_minmax(0,1fr)_auto]'">
                <Pick :label="`装备 ${index + 1} 词条 ${row + 1}`" :value="stat.canonical_id" none="未提供" :choices="tool.optionsFor(stat)" :change="value => tool.setStat(index, row, 'canonical_id', value)" />
                <Pick v-if="!nte()" :label="`装备 ${index + 1} 词条 ${row + 1} 的位置`" :value="stat.role" none="未提供" :choices="ROLES" :change="value => tool.setStat(index, row, 'role', value)" />
                <Input inputmode="decimal" placeholder="未提供" :aria-label="`装备 ${index + 1} 词条 ${row + 1} 的数值`" :aria-invalid="!isDecimal(stat.value) || undefined" :model-value="stat.value ?? ''" @update:model-value="value => tool.setStat(index, row, 'value', value)" />
                <Pick :label="`装备 ${index + 1} 词条 ${row + 1} 的单位`" :value="stat.unit" none="未提供" :choices="UNITS" :change="value => tool.setStat(index, row, 'unit', value)" />
                <Button variant="ghost" size="icon-sm" class="pointer-coarse:size-11 max-sm:col-start-3 max-sm:row-span-2 max-sm:row-start-1" :aria-label="`移除装备 ${index + 1} 词条 ${row + 1}`" @click="tool.removeStat(index, row)"><Trash2Icon /></Button>
              </li></ul>
              <p v-if="tool.statsOf(item).length" class="text-muted-foreground text-[13px]">10% 选“百分数”时填 10，选“比例”时填 0.1。</p>
              <Button size="sm" variant="outline" class="self-start" :disabled="nte() && !item.nte" @click="tool.addStat(index)"><PlusIcon data-icon="inline-start" />添加{{ nte() ? '副词条' : '词条' }}</Button>
              <fieldset v-if="item.nte?.kind === 'cartridge'"><legend class="font-medium">卡带主词条</legend><div class="mt-2 grid grid-cols-2 gap-2 sm:grid-cols-[minmax(0,1.4fr)_6rem_minmax(0,1fr)_minmax(0,1fr)]"><Pick label="卡带主词条" :value="item.nte.mainstat?.canonical_id" none="未提供" :choices="tool.statOptions" :change="value => tool.setMain(index, 'canonical_id', value)" /><Input inputmode="decimal" aria-label="卡带主词条的数值" placeholder="数值" :model-value="item.nte.mainstat?.value ?? ''" @update:model-value="value => tool.setMain(index, 'value', value)" /><Pick label="卡带主词条的单位" :value="item.nte.mainstat?.unit" none="未提供" :choices="UNITS" :change="value => tool.setMain(index, 'unit', value)" /><Input aria-label="卡带主词条的适用范围" placeholder="适用范围，可不填" :model-value="item.nte.mainstat?.context?.scope ?? ''" @update:model-value="value => tool.setMain(index, 'scope', value)" /></div></fieldset>
              <label class="flex items-start gap-2"><Checkbox class="mt-0.5" :disabled="nte() && !item.nte" :model-value="(nte() ? item.nte?.substats_complete : item.stats_complete) === true" @update:model-value="value => tool.setItem(index, nte() ? 'substats_complete' : 'stats_complete', value ? true : null)" />{{ nte() ? '我已核对，副词条列表完整' : '我已核对，主副词条都在上面，没列出的按零计算' }}</label>
            </div>
          </li></ul>
          <p v-if="tool.modelChanged" class="text-muted-foreground text-[13px]">权重有改动还没有保存，评分仍按上次保存的权重计算。</p>
          <form class="flex flex-wrap items-end gap-2" @submit.prevent="tool.score()"><Field class="max-w-64 min-w-40 flex-1"><FieldLabel :for="id + 'name'">配置名称</FieldLabel><Input :id="id + 'name'" v-model="tool.name" maxlength="80" /></Field><Button type="submit" size="sm" :disabled="tool.busy">计算评分</Button><Button type="button" size="sm" variant="outline" :disabled="tool.busy" @click="tool.saveConfig()">保存这套配置</Button></form>
          <div v-if="tool.result" role="status" class="border-t pt-3"><Score :score="tool.result" /></div>
        </TabsContent>

        <TabsContent value="compare" class="flex flex-col gap-4">
          <p v-if="!tool.saved.length" class="text-muted-foreground border-b pb-4">还没有保存的配置。在“装备与评分”里保存两套，就能用同一份权重对比。</p>
          <template v-else>
            <ul class="border-t"><li v-for="row in tool.saved" :key="row.id" class="flex items-center gap-2 border-b py-1.5"><span class="min-w-0 flex-1 [overflow-wrap:anywhere]">{{ row.data.name }}<span class="text-muted-foreground block text-[13px]">第 {{ row.revision }} 次修订</span></span><Button size="sm" variant="ghost" :aria-label="`载入配置 ${row.data.name}`" @click="tool.loadConfig(row); tab = 'items'">载入</Button><Button size="icon-sm" variant="ghost" class="pointer-coarse:size-11" :disabled="tool.busy" :aria-label="`删除配置 ${row.data.name}`" @click="removeConfig(row)"><Trash2Icon /></Button></li></ul>
            <div class="grid grid-cols-2 items-end gap-3 sm:grid-cols-[minmax(0,1fr)_minmax(0,1fr)_auto]"><Field v-for="side in ['a', 'b']" :key="side"><FieldLabel as="span">配置 {{ side.toUpperCase() }}</FieldLabel><Pick :label="`配置 ${side.toUpperCase()}`" :value="tool[side]" none="请选择" :disabled="tool.busy" :choices="tool.saved.map(row => ({ value: String(row.id), label: row.data.name }))" :change="value => tool[side] = value" /></Field><Button size="sm" class="max-sm:col-span-2" :disabled="tool.busy || !tool.a || !tool.b" @click="tool.compare()">按同一份权重对比</Button></div>
          </template>
          <div v-if="tool.comparison" role="status" class="flex flex-col gap-3 border-t pt-3">
            <dl class="flex flex-wrap gap-x-8 gap-y-3"><div v-for="side in ['a', 'b']" :key="side"><dt class="text-muted-foreground text-[13px]">{{ side.toUpperCase() }}，{{ statusText(tool.comparison[side].status) }}</dt><dd class="text-xl font-semibold">{{ tool.comparison[side].value ?? '—' }}</dd></div><div><dt class="text-muted-foreground text-[13px]">B 减 A</dt><dd class="text-xl font-semibold">{{ tool.comparison.delta ?? '—' }}</dd></div><div><dt class="text-muted-foreground text-[13px]">变化</dt><dd class="text-xl font-semibold">{{ tool.comparison.percent_delta == null ? '无法计算' : tool.comparison.percent_delta + '%' }}</dd></div></dl>
            <p v-if="tool.comparison.reason">{{ reasonText(tool.comparison.reason) }}。</p><p class="text-muted-foreground text-[13px]">两套都按模型 {{ tool.comparison.model_version }} 重新计算。</p>
            <details v-for="side in ['a', 'b']" :key="side"><summary class="cursor-pointer font-medium">{{ side.toUpperCase() }} 的明细</summary><div class="mt-2"><Score :score="tool.comparison[side]" /></div></details>
          </div>
        </TabsContent>

        <TabsContent value="json" class="flex flex-col gap-4">
          <p class="text-muted-foreground text-[13px]">这里是完整的配置，可以复制保存，也可以粘贴别处的内容。改动会马上反映到前面的表单，保存或评分前请再核对。</p>
          <Field><FieldLabel :for="id + 'model'">权重和公式（JSON）</FieldLabel><Textarea :id="id + 'model'" class="max-h-80 font-mono text-xs" spellcheck="false" :model-value="tool.modelJson" @update:model-value="value => tool.setModelJson(value)" /></Field>
          <Field><FieldLabel :for="id + 'items'">装备（JSON）</FieldLabel><Textarea :id="id + 'items'" class="max-h-80 font-mono text-xs" spellcheck="false" :model-value="tool.itemsJson" @update:model-value="value => tool.setItemsJson(value)" /></Field>
          <div class="flex flex-wrap gap-2"><Button size="sm" :disabled="tool.busy" @click="tool.saveModel()">保存权重</Button><Button size="sm" variant="outline" :disabled="tool.busy" @click="tool.score(); tab = 'items'">计算评分</Button></div>
        </TabsContent>
      </Tabs>
      <p v-if="tool.busy" role="status" class="text-muted-foreground flex items-center gap-2 text-[13px]"><Spinner />正在处理</p>
    </template>
  </section>
</template>
