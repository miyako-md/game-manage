<script setup>
import { computed } from 'vue'
import { ArrowDownIcon, ArrowUpIcon, PlusIcon, Trash2Icon } from '@lucide/vue'
import { pools, resources } from '../../draw-plan.js'
import { Button } from '@/components/ui/button'
import { Checkbox } from '@/components/ui/checkbox'
import { Field, FieldLabel } from '@/components/ui/field'
import { Input } from '@/components/ui/input'
import { Select, SelectContent, SelectGroup, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Sheet, SheetContent, SheetDescription, SheetFooter, SheetHeader, SheetTitle } from '@/components/ui/sheet'
import { confirm } from '@/app/confirm.js'
import { localInput, parseLocal, zone } from './plan-time.js'

/** Edits the draft in place; DrawPlanner.vue checks and saves it. Closing with changes asks first. */
const props = defineProps({ draft: { type: Object, required: true }, original: Object, game: { type: String, required: true }, preview: Object, problem: String, busy: Boolean, dirty: Boolean, now: Number, error: String })
const open = defineModel('open', { type: Boolean }), confirmed = defineModel('confirmed', { type: Boolean })
const emit = defineEmits(['save', 'discard'])
const RULES = { wuthering_waves: '每抽按 160 星声，月相可选按 1 比 1 折算。', nte: '每抽按 160 环石，弧盘可搭配三重钥匙，按十连计算，预算向上取整。', endfield: '干员每抽按 500 嵌晶玉。武器每十连按 1,980 武库配额，预算向上取整到十连。' }
const assets = computed(() => resources(props.game)), choices = computed(() => pools(props.game))
const same = computed(() => assets.value.some(({ key }) => props.draft.balances[key] != null) && assets.value.every(({ key }) => props.draft.balances[key] === props.original.balances[key]))
const number = value => value === '' || value == null ? null : Number(value)
function move(index, step) { const rows = props.draft.targets; rows.splice(index + step, 0, rows.splice(index, 1)[0]) }
async function close(next) {
  if (next) { open.value = true; return }
  if (props.busy || (props.dirty && !await confirm({ title: '放弃未保存的修改？', text: '刚才填写的余额、目标和收入不会保留。', action: '放弃修改' }))) return
  if (props.dirty) emit('discard')
  open.value = false
}
</script>
<template>
  <Sheet :open="open" @update:open="close">
    <SheetContent class="gap-0 data-[side=right]:w-full data-[side=right]:sm:max-w-2xl">
      <SheetHeader class="border-b px-5 py-4 pr-12"><SheetTitle class="text-xl">余额与目标</SheetTitle><SheetDescription>{{ RULES[game] }}时间按{{ zone }}。</SheetDescription></SheetHeader>
      <form id="plan-editor" class="flex flex-1 flex-col gap-7 overflow-y-auto overscroll-contain px-5 py-5" @submit.prevent="emit('save')">
        <fieldset :disabled="busy" class="contents">
          <section><div class="flex flex-wrap items-center justify-between gap-2"><h3 class="font-semibold">现有余额</h3><label v-if="same" class="flex items-center gap-2"><Checkbox v-model="confirmed" />已核对，余额没有变</label></div>
            <p class="text-muted-foreground text-[13px]">不知道的留空，不要填 0。只填适用而且没有过期的券。</p>
            <div class="mt-3 grid gap-4 sm:grid-cols-2"><Field v-for="asset in assets" :key="asset.key"><FieldLabel :for="'balance-' + asset.key">{{ asset.label }}</FieldLabel><Input :id="'balance-' + asset.key" type="number" inputmode="numeric" min="0" max="100000000" placeholder="未知" :model-value="draft.balances[asset.key] ?? ''" @update:model-value="value => draft.balances[asset.key] = number(value)" /></Field></div>
            <label v-if="game === 'wuthering_waves'" class="mt-3 flex items-center gap-2"><Checkbox v-model="draft.useMoon" />计入可以兑换的月相</label>
          </section>
          <section><div class="flex items-center justify-between gap-2"><h3 class="font-semibold">抽卡目标</h3><Button type="button" size="sm" variant="outline" :disabled="draft.targets.length >= 20" @click="draft.targets.push({ name: '', pool: 'limited', pulls: null, deadline: null })"><PlusIcon data-icon="inline-start" />添加目标</Button></div>
            <p class="text-muted-foreground text-[13px]">资源从上到下优先分配。预算是你打算再抽的次数，不代表保底。</p>
            <ol><li v-for="(goal, index) in draft.targets" :key="index" class="border-b py-4">
              <div class="mb-3 flex items-center gap-1"><span class="flex-1 font-medium">优先级 {{ index + 1 }}</span><Button type="button" variant="ghost" size="icon-sm" class="pointer-coarse:size-11" :disabled="!index" :aria-label="`上移目标 ${index + 1}`" @click="move(index, -1)"><ArrowUpIcon /></Button><Button type="button" variant="ghost" size="icon-sm" class="pointer-coarse:size-11" :disabled="index === draft.targets.length - 1" :aria-label="`下移目标 ${index + 1}`" @click="move(index, 1)"><ArrowDownIcon /></Button><Button type="button" variant="ghost" size="icon-sm" class="pointer-coarse:size-11" :aria-label="`移除目标 ${index + 1}`" @click="draft.targets.splice(index, 1)"><Trash2Icon /></Button></div>
              <div class="grid gap-4 sm:grid-cols-2">
                <Field><FieldLabel :for="`goal-name-${index}`">角色或武器</FieldLabel><Input :id="`goal-name-${index}`" v-model="goal.name" maxlength="40" /></Field>
                <Field><FieldLabel :for="`goal-pool-${index}`">卡池</FieldLabel><Select v-model="goal.pool"><SelectTrigger :id="`goal-pool-${index}`" class="w-full"><SelectValue /></SelectTrigger><SelectContent><SelectGroup><SelectItem v-for="pool in choices" :key="pool.key" :value="pool.key">{{ pool.label }}</SelectItem></SelectGroup></SelectContent></Select></Field>
                <Field><FieldLabel :for="`goal-pulls-${index}`">预算抽数</FieldLabel><Input :id="`goal-pulls-${index}`" type="number" inputmode="numeric" min="1" max="100000" :model-value="goal.pulls ?? ''" @update:model-value="value => goal.pulls = number(value)" /></Field>
                <Field><FieldLabel :for="`goal-end-${index}`">卡池截止</FieldLabel><Input :id="`goal-end-${index}`" type="datetime-local" min="1970-01-02T00:00" max="9999-12-30T23:59" :model-value="localInput(goal.deadline)" @update:model-value="value => goal.deadline = parseLocal(value)" /></Field>
              </div>
              <p v-if="preview.targets[index]?.expired" class="text-muted-foreground mt-2 text-[13px]">已截止，不占用资源。</p>
              <p v-else-if="preview.targets[index] && !preview.targets[index].invalid" class="mt-2 text-[13px]">含预计收入可分 {{ preview.targets[index].projected }} / {{ preview.targets[index].required }} 抽，{{ preview.targets[index].gap ? `还差 ${preview.targets[index].gap} 抽` : '预算已够' }}</p>
            </li></ol>
          </section>
          <section><div class="flex items-center justify-between gap-2"><h3 class="font-semibold">预计收入</h3><Button type="button" size="sm" variant="outline" :disabled="draft.income.length >= 50" @click="draft.income.push({ resource: 'currency', amount: null, at: null })"><PlusIcon data-icon="inline-start" />添加收入</Button></div>
            <p class="text-muted-foreground text-[13px]">只计入目标截止前预计到账的资源，现有余额不变。</p>
            <ol><li v-for="(row, index) in draft.income" :key="index" class="grid gap-4 border-b py-4 sm:grid-cols-[1fr_1fr_1.4fr_auto] sm:items-end">
              <Field><FieldLabel :for="`income-kind-${index}`">资源</FieldLabel><Select v-model="row.resource"><SelectTrigger :id="`income-kind-${index}`" class="w-full"><SelectValue /></SelectTrigger><SelectContent><SelectGroup><SelectItem v-for="asset in assets" :key="asset.key" :value="asset.key">{{ asset.label }}</SelectItem></SelectGroup></SelectContent></Select></Field>
              <Field><FieldLabel :for="`income-amount-${index}`">数量</FieldLabel><Input :id="`income-amount-${index}`" type="number" inputmode="numeric" min="1" max="100000000" :model-value="row.amount ?? ''" @update:model-value="value => row.amount = number(value)" /></Field>
              <Field><FieldLabel :for="`income-at-${index}`">到账时间{{ row.at && row.at <= now ? '（已到期）' : '' }}</FieldLabel><Input :id="`income-at-${index}`" type="datetime-local" min="1970-01-02T00:00" max="9999-12-30T23:59" :model-value="localInput(row.at)" @update:model-value="value => row.at = parseLocal(value)" /></Field>
              <Button type="button" variant="ghost" size="icon" class="pointer-coarse:size-11" :aria-label="`移除收入 ${index + 1}`" @click="draft.income.splice(index, 1)"><Trash2Icon /></Button>
            </li></ol>
          </section>
        </fieldset>
      </form>
      <SheetFooter class="flex-row flex-wrap items-center border-t px-5 py-4"><p class="min-w-40 flex-1 text-[13px]" :class="(error || problem) && 'text-destructive'" role="status">{{ error || (dirty ? problem || '有未保存的修改' : '') }}</p><Button variant="outline" :disabled="busy" @click="close(false)">取消</Button><Button type="submit" form="plan-editor" :disabled="busy || !dirty || !!problem">{{ busy ? '正在保存' : '保存' }}</Button></SheetFooter>
    </SheetContent>
  </Sheet>
</template>
