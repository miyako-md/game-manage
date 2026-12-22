<script setup>
import { computed, onBeforeUnmount, ref, watch } from 'vue'
import { pools } from '../../draw-plan.js'
import { percent } from '../../draw-odds.js'
import { Button } from '@/components/ui/button'
import { Checkbox } from '@/components/ui/checkbox'
import { Field, FieldLabel } from '@/components/ui/field'
import { Input } from '@/components/ui/input'
import { ToggleGroup, ToggleGroupItem } from '@/components/ui/toggle-group'
import Meter from '@/components/Meter.vue'
import OutLink from '@/components/OutLink.vue'

/** Chances and simulations for one pool, computed by the server from the draft. An answer to an older input is dropped. */
const props = defineProps({ game: { type: String, required: true }, plan: { type: Object, required: true }, preview: Object, rules: Object, analyze: Function, busy: Boolean, problem: String, now: Number })
const emit = defineEmits(['calibrate'])
const pool = ref(props.plan.targets.find(goal => goal.deadline > props.now)?.pool ?? 'limited')
const rule = computed(() => props.rules[pool.value]), state = computed(() => props.plan.pity?.[pool.value]), prize = computed(() => rule.value.up == null ? '最高稀有度' : '当期 UP')
const available = computed(() => { const count = Math.min(500, props.preview.available[pool.value]); return count - count % rule.value.step })
const pulls = ref(available.value || 10), pending = ref(false), result = ref(null), error = ref('')
const valid = computed(() => Number.isInteger(pulls.value) && pulls.value > 0 && pulls.value <= 500 && pulls.value % rule.value.step === 0)
const blocked = computed(() => props.busy || pending.value || !!props.problem || !valid.value)
function select(key) { if (key && key !== pool.value) { pool.value = key; pulls.value = available.value || 10 } }
function change(field, value) {
  const next = { ...state.value, [field]: value }
  if (next.used) next.progress = 0
  emit('calibrate', pool.value, next)
}
function toggle(on) { const start = { pity: 0, guaranteed: false, progress: 0, used: false }; emit('calibrate', pool.value, on ? Object.fromEntries(rule.value.fields.map(field => [field, start[field]])) : null) }
let ticket = 0
function clear() { ticket++; pending.value = false; error.value = ''; result.value = null }
const elapsed = computed(() => props.plan.targets.filter(goal => goal.deadline <= props.now).length + props.plan.income.filter(row => row.at <= props.now).length)
watch([pool, pulls, () => props.plan, elapsed], clear, { deep: true, flush: 'sync' })
onBeforeUnmount(clear)
async function run(simulate) {
  if (blocked.value) return
  clear()
  const mine = ticket
  pending.value = true
  try { const answer = await props.analyze(props.plan, pool.value, pulls.value, simulate); if (mine === ticket) result.value = answer }
  catch (failure) { if (mine === ticket) error.value = failure.status === 409 ? '规划已在别处变化，请重新读取规划后再试。' : failure.status === 422 ? '请检查保底进度、目标和预计收入是否完整。' : '试算失败，请确认当前角色后重试。' }
  finally { if (mine === ticket) pending.value = false }
}
const number = value => value === '' ? NaN : Number(value)
const sample = computed(() => result.value?.simulation)
</script>
<template>
  <section aria-labelledby="odds-title">
    <div class="flex flex-wrap items-center justify-between gap-2"><h3 id="odds-title" class="font-semibold">保底、概率与模拟</h3><ToggleGroup :model-value="pool" type="single" variant="outline" size="sm" aria-label="试算的卡池" @update:model-value="select"><ToggleGroupItem v-for="row in pools(game)" :key="row.key" :value="row.key" class="px-2.5">{{ row.label }}</ToggleGroupItem></ToggleGroup></div>
    <p class="mt-1">最高稀有度每 {{ rule.hard }} 抽保底，基础概率 {{ percent(rule.base) }}。</p>
    <p class="text-muted-foreground max-w-prose text-[13px]">{{ rule.note }} <OutLink v-if="rule.source?.startsWith('https://')" :href="rule.source">规则来源</OutLink></p>
    <div class="mt-3 grid items-start gap-x-8 gap-y-4 lg:grid-cols-2">
      <div class="flex flex-col gap-3">
        <label class="flex items-center gap-2"><Checkbox :model-value="!!state" :disabled="busy" @update:model-value="toggle" />我知道这个池的保底进度</label>
        <p v-if="!state" class="text-muted-foreground text-[13px]">不知道时按零进度试算，结果偏保守。换池或抽卡后请重新校准。</p>
        <template v-else>
          <Field><FieldLabel for="odds-pity">{{ rule.step === 10 ? '上次出最高稀有度的十连之后，已抽件数' : '距上次最高稀有度的抽数' }}</FieldLabel><Input id="odds-pity" type="number" min="0" :max="rule.hard - rule.step" :step="rule.step" :disabled="busy" :model-value="Number.isNaN(state.pity) ? '' : state.pity" @update:model-value="value => change('pity', number(value))" /></Field>
          <label v-if="rule.fields.includes('guaranteed')" class="flex items-center gap-2"><Checkbox :model-value="state.guaranteed" :disabled="busy" @update:model-value="value => change('guaranteed', value)" />上次已歪，下次必出 UP</label>
          <Field v-if="rule.fields.includes('progress') && !state.used"><FieldLabel for="odds-progress">{{ game === 'nte' ? '上次出 UP 的十连之后，已抽件数' : '当期有效累计抽数' }}</FieldLabel><Input id="odds-progress" type="number" min="0" :max="rule.cap - rule.step" :step="rule.step" :disabled="busy" :model-value="Number.isNaN(state.progress) ? '' : state.progress ?? 0" @update:model-value="value => change('progress', number(value))" /></Field>
          <label v-if="rule.fields.includes('used')" class="flex items-center gap-2"><Checkbox :model-value="state.used" :disabled="busy" @update:model-value="value => change('used', value)" />当期首次保底已经用掉</label>
        </template>
      </div>
      <div class="flex flex-col gap-3">
        <Field><FieldLabel for="odds-pulls">试算抽数，{{ rule.step }} 至 500{{ rule.step === 10 ? '，整十抽' : '' }}</FieldLabel><Input id="odds-pulls" type="number" :min="rule.step" max="500" :step="rule.step" :model-value="Number.isNaN(pulls) ? '' : pulls" @update:model-value="value => pulls = number(value)" /></Field>
        <div class="flex flex-wrap gap-2"><Button size="sm" :disabled="blocked" @click="run(false)">计算概率</Button><Button size="sm" variant="outline" :disabled="blocked" @click="run(true)">模拟一次</Button><Button size="sm" variant="ghost" :disabled="!available" @click="pulls = available">用现有的 {{ available }} 抽</Button></div>
        <p class="text-muted-foreground text-[13px]">试算不扣资源，也不改目标。{{ preview.uncertainPools[pool] ? '余额不全，只计入已知的资源。' : '' }}</p>
        <p v-if="problem || !valid || error || pending" role="status" :class="!pending && 'text-destructive'">{{ problem || (!valid ? '请按步长填写有效的抽数。' : error || '正在试算') }}</p>
      </div>
    </div>
    <div v-if="result" class="mt-4 border-t pt-4">
      <div role="status"><p>{{ result.selected.pulls }} 抽至少得到一次{{ prize }}：<b class="text-2xl font-semibold">{{ percent(result.selected.probability) }}</b></p><p class="text-muted-foreground text-[13px]">下 {{ rule.step }} 抽得到{{ prize }}的概率 {{ percent(result.selected.next) }}，最高稀有度最多还需 {{ result.selected.remaining }} 抽{{ rule.up == null ? '' : result.selected.targetRemaining == null ? '，当前没有 UP 硬保底' : `，UP 最多还需 ${result.selected.targetRemaining} 抽` }}。</p></div>
      <div v-if="sample" class="bg-muted mt-3 rounded-md px-3.5 py-3"><p class="font-medium">模拟 {{ sample.pulls }} 抽，{{ sample.hit ? '得到了' : '没有得到' }}{{ prize }}</p><p v-if="sample.events.length" class="mt-1">{{ sample.events.map(event => `第 ${event.pull} 抽 ${event.up == null ? '最高稀有度' : event.up ? 'UP' : '非 UP'}`).join('，') }}</p><p class="text-muted-foreground mt-1 text-[13px]">结束时垫了 {{ sample.state.pity }} 抽{{ sample.state.guaranteed ? '，下次最高稀有度必为 UP' : '' }}{{ sample.state.used ? '，首次保底已用掉' : '' }}。只是一次随机结果。</p></div>
      <template v-if="result.targets.length"><h4 class="mt-4 font-medium">全部目标{{ result.joint == null ? '' : `都达成的概率约 ${percent(result.joint)}` }}</h4>
        <ol><li v-for="goal in result.targets" :key="goal.index" class="grid gap-x-6 gap-y-1 border-b py-2.5 sm:grid-cols-[minmax(0,1fr)_minmax(0,1fr)_5rem] sm:items-center"><p><span class="font-medium">{{ goal.index + 1 }}. {{ goal.name }}</span><span class="text-muted-foreground block text-[13px]">{{ rules[goal.pool].label }}，预计 {{ goal.projected }} / {{ goal.required }} 抽{{ goal.uncertain ? '，余额不全' : '' }}</span></p><div><Meter :value="goal.probability * 100" :max="100" :game="game" :label="goal.name + '的达成概率'" /><p class="text-muted-foreground mt-1 text-[13px]">{{ goal.advice }}{{ goal.targetRemaining == null ? '' : `，保底预算 ${goal.targetRemaining} 抽` }}，{{ goal.reset ? '新池按零进度' : goal.calibrated ? '按已校准的进度' : '未校准，按零进度' }}</p></div><b class="text-lg font-semibold sm:text-right">{{ percent(goal.probability) }}</b></li></ol>
        <p class="text-muted-foreground mt-2 max-w-prose text-[13px]">按优先级分配含预计收入的固定预算，假设每个目标在不同期，结余不转用。同池后面的目标按前面成功、下期零进度估算。常驻池只计任意最高稀有度。每个目标最多试算 500 抽。</p>
      </template>
      <p v-else class="text-muted-foreground mt-3 text-[13px]">在规划里添加未截止的目标，就能按优先级比较达成概率。</p>
    </div>
  </section>
</template>
