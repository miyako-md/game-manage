<script setup>
import { computed, onBeforeUnmount, onMounted, ref, shallowRef } from 'vue'
import { PencilIcon } from '@lucide/vue'
import { toast } from 'vue-sonner'
import { calculatePlan, createPlan, pools, resources } from '../../draw-plan.js'
import { drawPlanClient } from '../../draw-plan-api.js'
import { pityProblem } from '../../draw-odds.js'
import { Button } from '@/components/ui/button'
import { Spinner } from '@/components/ui/spinner'
import Block from '@/components/Block.vue'
import Meter from '@/components/Meter.vue'
import Notice from '@/components/Notice.vue'
import { confirm } from '@/app/confirm.js'
import { useWorkspace } from '@/app/workspace.js'
import DrawOdds from './DrawOdds.vue'
import DrawReminders from './DrawReminders.vue'
import Fold from './Fold.vue'
import PlanEditor from './PlanEditor.vue'
import { copy, localText, zone } from './plan-time.js'

/**
 * Balances, goals and odds of the selected character. The plan is saved with a revision: a plan that
 * changed elsewhere is never overwritten, and typed input survives a failed save.
 * The tab is mounted anew for another character, so one instance only ever talks to one plan.
 * `rules` hands the server's rules of the game to the first screen of the page.
 */
const props = defineProps({ game: { type: String, required: true } }), emit = defineEmits(['rules'])
const { now, guard } = useWorkspace()
const stored = shallowRef(null), rules = shallowRef(null), draft = ref(null), busy = ref(false), error = ref(''), editing = ref(false), confirmed = ref(false)
let client, revision, ticket = 0
const original = computed(() => stored.value || createPlan(props.game))
const dirty = computed(() => !!draft.value && (confirmed.value || JSON.stringify(draft.value) !== JSON.stringify(original.value)))
onBeforeUnmount(guard(() => dirty.value))
onBeforeUnmount(() => { ticket++ })
function reset() { draft.value = copy(original.value); confirmed.value = false }
async function transfer(plan) {
  if (busy.value) return false
  const mine = ++ticket
  busy.value = true; error.value = ''
  try {
    client ??= drawPlanClient(props.game)
    const answer = plan ? await client.save(revision, plan) : await client.load()
    if (mine !== ticket) return false
    revision = answer.revision; rules.value = answer.rules; stored.value = answer.plan
    emit('rules', answer.rules)
    reset()
    return true
  } catch (failure) {
    if (mine !== ticket) return false
    error.value = failure.status === 409 ? '规划或账号已在别处变化，没有覆盖原来的数据。请重新读取后再编辑。' : failure.status === 422 ? '请检查资源数量、目标和时间是否有效。' : plan ? '没有确认保存结果，输入已保留，可以重试或重新读取。' : '暂时无法读取规划，请确认角色授权有效后重试。'
    return false
  } finally { if (mine === ticket) busy.value = false }
}
onMounted(() => transfer())
async function reload() {
  if (dirty.value && !await confirm({ title: '重新读取规划？', text: '未保存的修改会丢失。', action: '重新读取' })) return
  editing.value = false; transfer()
}

const assets = computed(() => resources(props.game)), poolName = key => pools(props.game).find(pool => pool.key === key)?.label
const preview = computed(() => calculatePlan(props.game, draft.value, now.value))
const hasBalance = computed(() => assets.value.some(({ key }) => draft.value.balances[key] != null))
const amount = (value, max) => Number.isInteger(value) && value > 0 && value <= max
const problem = computed(() => {
  const pity = pityProblem(rules.value, draft.value.pity)
  if (pity) return pity
  if (assets.value.some(({ key }) => { const value = draft.value.balances[key]; return value != null && value !== 0 && !amount(value, 1e8) })) return '余额请填 0 至 1 亿的整数，不知道可以留空。'
  const goal = draft.value.targets.findIndex(row => !row.name.trim() || !amount(row.pulls, 1e5) || !row.deadline)
  if (goal >= 0) return `请补全目标 ${goal + 1} 的名称、抽数（1 至 10 万）和截止时间。`
  const income = draft.value.income.findIndex(row => !amount(row.amount, 1e8) || !row.at)
  return income >= 0 ? `请补全预计收入 ${income + 1} 的数量（1 至 1 亿）和到账时间。` : ''
})
async function save() {
  if (busy.value || problem.value || !dirty.value) return
  const plan = copy(draft.value)
  const changed = assets.value.some(({ key }) => plan.balances[key] !== original.value.balances[key])
  if (!hasBalance.value) plan.calibratedAt = null
  else if (changed || confirmed.value) plan.calibratedAt = Date.now()
  for (const goal of plan.targets) goal.name = goal.name.trim()
  if (await transfer(plan)) { editing.value = false; toast.success('规划已保存') }
}
function calibrate(pool, state) {
  const pity = { ...draft.value.pity }
  if (state) pity[pool] = state; else delete pity[pool]
  if (Object.keys(pity).length || original.value.pity) draft.value.pity = pity; else delete draft.value.pity
}
const due = computed(() => draft.value.income.filter(row => row.at && row.at <= now.value).length)
</script>
<template>
  <Block title="抽卡规划">
    <template #actions><Button v-if="draft" size="sm" variant="outline" :disabled="busy" @click="editing = true"><PencilIcon data-icon="inline-start" />{{ stored ? '编辑余额与目标' : '填写余额与目标' }}</Button></template>
    <Notice v-if="error" tone="error" class="mb-3">{{ error }}<template #action><Button size="sm" variant="outline" :disabled="busy" @click="reload">重新读取</Button></template></Notice>
    <p v-if="!draft && busy" role="status" class="text-muted-foreground flex items-center gap-2 py-3"><Spinner />正在读取规划</p>
    <template v-if="draft">
      <p v-if="!hasBalance && !draft.targets.length" class="text-muted-foreground pb-3">填写手上的抽卡资源和想要的目标，这里会按优先级算出还差多少抽。</p>
      <template v-else>
        <p v-if="due" class="text-destructive mb-2">有 {{ due }} 笔预计收入已经到期，没有自动计入余额。请按实际到账重新校准，并移除已核对的收入。</p>
        <dl class="flex flex-wrap gap-x-10 gap-y-3 pb-3"><div v-for="pool in pools(game)" :key="pool.key"><dt class="text-muted-foreground text-[13px]">{{ pool.label }}可抽</dt><dd class="text-muted-foreground"><b class="num text-foreground text-[2rem] leading-none">{{ preview.uncertainPools[pool.key] ? '≥' : '' }}{{ preview.available[pool.key] }}</b> 抽</dd></div></dl>
        <ol v-if="draft.targets.length"><li v-for="(goal, index) in draft.targets" :key="index" class="grid gap-x-6 gap-y-1.5 border-t py-3 sm:grid-cols-[minmax(0,1fr)_minmax(0,1.4fr)_9rem] sm:items-center">
          <p class="min-w-0"><span class="font-medium [overflow-wrap:anywhere]">{{ index + 1 }}. {{ goal.name }}</span><span class="text-muted-foreground block text-[13px]">{{ poolName(goal.pool) }}，预算 {{ goal.pulls }} 抽</span></p>
          <p v-if="preview.targets[index].expired" class="text-muted-foreground sm:col-span-2">已截止，预算已释放</p>
          <template v-else><div><Meter :value="preview.targets[index].projected" :max="preview.targets[index].required" :game="game" :label="goal.name + '的预算'" /><p class="mt-1 text-[13px]">现有可分 {{ preview.targets[index].current }} 抽，含预计收入 {{ preview.targets[index].projected }} / {{ preview.targets[index].required }} 抽</p></div><p class="sm:text-right"><span class="block font-medium">{{ preview.targets[index].gap ? `还差 ${preview.targets[index].gap} 抽` : '预算已够' }}</span><span class="text-muted-foreground text-[13px]">{{ localText(goal.deadline) }} 截止{{ preview.targets[index].uncertain ? '，部分余额未知' : '' }}</span></p></template>
        </li></ol>
        <Fold title="余额与预计收入" :note="draft.calibratedAt ? `校准于 ${localText(draft.calibratedAt)}` : '还没有填写余额'">
          <p class="text-muted-foreground text-[13px]">{{ draft.calibratedAt ? `余额由你填写，校准于 ${localText(draft.calibratedAt)}。` : '' }}时间按{{ zone }}。抽卡后请重新核对余额。</p>
          <dl class="grid gap-x-8 sm:grid-cols-2"><div v-for="asset in assets" :key="asset.key" class="flex justify-between gap-3 border-b py-2"><dt class="text-muted-foreground">{{ asset.label }}{{ asset.key === 'moon' && !draft.useMoon ? '（未计入）' : '' }}</dt><dd class="font-medium">{{ draft.balances[asset.key] ?? '未填写' }}</dd></div><div v-for="(row, index) in draft.income" :key="index" class="flex justify-between gap-3 border-b py-2"><dt class="text-muted-foreground">{{ localText(row.at) }} 到账{{ row.at <= now ? '，待核对' : '' }}</dt><dd class="font-medium">{{ assets.find(asset => asset.key === row.resource)?.label }} +{{ row.amount }}</dd></div></dl>
          <p class="text-muted-foreground mt-3 text-[13px]">各池分别估算，共用货币按目标顺序只分配一次。抽数是你自己定的预算，不代表保底。{{ preview.uncertain ? '≥ 表示部分余额未知，只能给出下限。' : '' }}</p>
        </Fold>
      </template>
      <Fold v-if="rules" title="保底、概率与模拟" note="试算抽多少次能得到，或模拟一次"><DrawOdds :game="game" :rules="rules" :plan="draft" :preview="preview" :busy="busy" :problem="problem" :now="now" :analyze="(plan, pool, pulls, simulate) => client.analyze(revision, plan, pool, pulls, simulate)" @calibrate="calibrate" /></Fold>
      <DrawReminders v-if="client.reminders" :class="(!dirty || editing) && '-mb-3 md:-mb-4'" :api="client.reminders" />
      <div v-if="dirty && !editing" class="bg-card sticky bottom-20 z-10 mt-3 flex flex-wrap items-center gap-3 rounded-lg border px-3.5 py-2.5 md:bottom-4"><p class="flex-1">{{ problem || '保底进度有改动，还没有保存。' }}</p><Button size="sm" variant="outline" :disabled="busy" @click="reset">撤销改动</Button><Button size="sm" :disabled="busy || !!problem" @click="save">保存</Button></div>
      <PlanEditor v-model:open="editing" v-model:confirmed="confirmed" :draft="draft" :original="original" :game="game" :preview="preview" :problem="problem" :busy="busy" :dirty="dirty" :now="now" :error="error" @save="save" @discard="reset" />
    </template>
  </Block>
</template>
