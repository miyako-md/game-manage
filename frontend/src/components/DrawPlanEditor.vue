<script setup>
import { computed, ref, watch, onMounted, onBeforeUnmount } from 'vue'
import { createPlan, resources, pools, calculatePlan } from '../draw-plan.js'
import MenuSelect from './MenuSelect.vue'
import DrawOdds from './DrawOdds.vue'
import { pityProblem } from '../draw-odds.js'

const props = defineProps({ game: { type:String, required:true }, plan:Object, busy:Boolean, rules:Object, analyze:Function })
const emit = defineEmits(['save', 'dirty'])
const clock = ref(Date.now())
let timer
onMounted(() => { timer = setInterval(() => { clock.value = Date.now() }, 15000) })
onBeforeUnmount(() => clearInterval(timer))
const zone = Intl.DateTimeFormat().resolvedOptions().timeZone
const localTime = ms => {
  if (!ms) return ''
  const date = new Date(ms)
  return new Date(ms - date.getTimezoneOffset() * 60000).toISOString().slice(0, 16)
}
const stamp = ms => localTime(ms).replace('T', ' ')
function parseTime(value) {
  const ms = Date.parse(value)
  return Number.isFinite(ms) && localTime(ms) === value ? ms : null
}
const copy = value => JSON.parse(JSON.stringify(value))
const original = computed(() => props.plan || createPlan(props.game))
const draft = ref(copy(original.value))
const editing = ref(false)
const confirmed = ref(false)
function reset() {
  draft.value = copy(original.value)
  editing.value = false
  confirmed.value = false
}
watch([() => props.plan, () => props.game], reset)
const dirty = computed(() => confirmed.value || JSON.stringify(draft.value) !== JSON.stringify(original.value))
watch(dirty, value => emit('dirty', value))
const options = list => list.map(({ key, label }) => ({ value:key, label }))
const poolChoices = computed(() => options(pools(props.game)))
const assets = computed(() => resources(props.game))
const resourceChoices = computed(() => options(assets.value))
const poolName = pool => poolChoices.value.find(p => p.value === pool)?.label
const hasBalance = computed(() => assets.value.some(({key}) => draft.value.balances[key] != null))
const balanceChanged = computed(() => assets.value.some(({key}) => draft.value.balances[key] !== original.value.balances[key]))
const preview = computed(() => calculatePlan(props.game, draft.value, clock.value))
const due = computed(() => draft.value.income.filter(item => item.at && item.at <= clock.value).length)
const rule = computed(() => ({
  wuthering_waves:'每抽按 160 星声，月相可选按 1 比 1 折算。',
  nte:'每抽按 160 环石，弧盘可搭配三重钥匙，按十连计算，预算向上取整。',
  endfield:'干员每抽按 500 嵌晶玉。武器按每 1,980 武库配额十连，预算向上取整到十连。',
})[props.game])
function move(index, step) {
  const rows = draft.value.targets
  rows.splice(index + step, 0, rows.splice(index, 1)[0])
}
const validAmount = (n, max) => Number.isInteger(n) && n > 0 && n <= max
const problem = computed(() => {
  const invalid = pityProblem(props.rules,draft.value.pity)
  if (invalid) return invalid
  if (assets.value.some(({key}) => {
    const n = draft.value.balances[key]
    return n != null && n !== 0 && !validAmount(n, 1e8)
  })) return '余额请填写 0 至 1 亿的整数，未知可留空。'
  const target = draft.value.targets.findIndex(t => !t.name.trim() || !validAmount(t.pulls, 1e5) || !t.deadline)
  if (target >= 0) return '请补全目标 ' + (target + 1) + ' 的名称、抽数（1 至 10 万整数）与截止时间。'
  const income = draft.value.income.findIndex(item => !validAmount(item.amount, 1e8) || !item.at)
  if (income >= 0) return '请补全收入 ' + (income + 1) + ' 的数量（1 至 1 亿整数）与到账时间。'
  return ''
})
function calibrate(pool, state) {
  const next = {...draft.value.pity}
  if (state) next[pool] = state
  else delete next[pool]
  if (Object.keys(next).length || original.value.pity) draft.value.pity = next
  else delete draft.value.pity
}
function save() {
  if (props.busy || problem.value || !dirty.value) return
  const payload = copy(draft.value)
  if (!hasBalance.value) payload.calibratedAt = null
  else if (balanceChanged.value || confirmed.value) payload.calibratedAt = Date.now()
  payload.targets.forEach(t => { t.name = t.name.trim() })
  emit('save', payload)
}
</script>

<template>
  <div class="planner">
    <div class="heading">
      <p v-if="!hasBalance">手动填写余额，按目标优先级计算还差多少抽。</p>
      <p v-else-if="confirmed || balanceChanged">保存后更新校准时间</p>
      <p v-else>手动校准于 {{ stamp(draft.calibratedAt) }} · {{ zone }}</p>
      <button v-if="!editing" type="button" class="ui-button small-button soft" :disabled="busy" @click="editing = true">{{ plan ? '编辑规划' : '开始规划' }}</button>
    </div>
    <template v-if="hasBalance || draft.targets.length || draft.income.length || editing">
      <div class="capacity">
        <div v-for="{key,label} in pools(game)" :key="key">
          <span>{{ label }}</span>
          <strong>{{ preview.uncertainPools[key] ? '≥' : '' }}{{ preview.available[key] }}</strong> 抽
        </div>
      </div>
      <p>各池单独估算，共用货币只分配一次。{{ preview.uncertain ? '≥ 只计已知余额。' : '' }}</p>
      <details v-if="!editing" class="breakdown">
        <summary>余额与预计收入（{{ draft.income.length }} 笔）</summary>
        <div class="heading" v-for="asset in assets" :key="asset.key">
          <span>{{ asset.label }}{{ asset.key === 'moon' && !draft.useMoon ? '（未计入）' : '' }}</span>
          <b>{{ draft.balances[asset.key] ?? '未知' }}</b>
        </div>
        <p>{{ rule }} 抽卡后请重新核对余额。</p>
        <p v-if="draft.income.length">预计到账 · {{ zone }}</p>
        <div class="heading" v-for="(item,index) in draft.income" :key="index">
          <span>{{ stamp(item.at) }}{{ item.at <= clock ? '（待核对）' : '' }}</span>
          <b>{{ assets.find(a => a.key === item.resource)?.label }} +{{ item.amount }}</b>
        </div>
      </details>
      <p v-if="due" class="attention">有 {{ due }} 笔预计收入已到期，未自动计入余额。请按实际到账重新校准并移除已核对的收入。</p>
      <div v-if="!editing && draft.targets.length" class="targets">
        <div v-for="(target,i) in draft.targets" :key="i">
          <div class="heading">
            <b>{{ i + 1 }} · {{ target.name }}</b>
            <span>{{ poolName(target.pool) }} · {{ stamp(target.deadline) }} 截止</span>
          </div>
          <p v-if="preview.targets[i].expired">已截止，释放预算</p>
          <template v-else>
            <div class="track" aria-hidden="true">
              <i :style="{width:100 * preview.targets[i].projected / preview.targets[i].required + '%'}" />
              <i :style="{width:100 * preview.targets[i].current / preview.targets[i].required + '%'}" />
            </div>
            <div class="heading">
              <span>现有可分 {{ preview.targets[i].current }} 抽 · 含预计 {{ preview.targets[i].projected }} / {{ preview.targets[i].required }} 抽</span>
              <b class="gap">{{ preview.targets[i].gap ? '预计还差 ' + preview.targets[i].gap + ' 抽' : '预计够用' }}</b>
            </div>
            <p v-if="preview.targets[i].uncertain">部分余额未知，按已知资源估算。</p>
          </template>
        </div>
      </div>
      <p v-if="draft.targets.length && !editing">按上方顺序分配资源，截止时间按 {{ zone }} 显示。抽数为自定预算，不代表保底。</p>
    </template>

    <form v-if="editing" @submit.prevent="save">
      <fieldset :disabled="busy">
        <div class="heading">
          <h4>资源余额</h4>
          <button v-if="hasBalance && !balanceChanged" type="button" class="ui-button small-button" :disabled="confirmed" @click="confirmed = true">{{ confirmed ? '已核对，待保存' : '确认余额未变' }}</button>
        </div>
        <div class="balances">
          <label v-for="{key,label} in assets" :key="key">{{ label }}
            <input type="number" inputmode="numeric" min="0" max="100000000" placeholder="未知" :value="draft.balances[key]" @input="draft.balances[key] = $event.target.value === '' ? null : $event.target.valueAsNumber">
          </label>
        </div>
        <label v-if="game === 'wuthering_waves'" class="moon"><input type="checkbox" v-model="draft.useMoon">计入可兑换的月相</label>
        <p>{{ rule }} 仅填适用且有效的券，抽卡后请重新核对余额。</p>
        <div class="heading">
          <h4>抽卡目标</h4>
          <button type="button" class="ui-button small-button" :disabled="draft.targets.length >= 20" @click="draft.targets.push({ name:'', pool:'limited', pulls:null, deadline:null })">添加目标</button>
        </div>
        <p>从上到下优先分配。预算是你打算再抽的次数，不代表保底。所有时间均为本地时间（{{ zone }}）。</p>
        <div v-for="(target,i) in draft.targets" :key="i" class="entry">
          <div class="heading">
            <b>优先级 {{ i+1 }}</b>
            <div class="actions">
              <button class="ui-button small-button" type="button" :disabled="!i" :aria-label="'上移目标 ' + (i+1)" @click="move(i,-1)">上移</button>
              <button class="ui-button small-button" type="button" :disabled="i === draft.targets.length - 1" :aria-label="'下移目标 ' + (i+1)" @click="move(i,1)">下移</button>
              <button class="ui-button small-button ghost" type="button" :aria-label="'移除目标 ' + (i+1)" @click="draft.targets.splice(i,1)">移除</button>
            </div>
          </div>
          <div class="fields">
            <label>目标名称<input v-model="target.name" maxlength="40" required placeholder="角色或武器名"></label>
            <div class="field">适用卡池<MenuSelect v-model="target.pool" :label="'目标卡池 ' + (i+1)" :options="poolChoices" :disabled="busy"/></div>
            <label>预算抽数<input v-model.number="target.pulls" type="number" required min="1" max="100000" inputmode="numeric"></label>
            <label class="time">卡池截止时间<input type="datetime-local" min="1970-01-02T00:00" max="9999-12-30T23:59" required :value="localTime(target.deadline)" @input="target.deadline = parseTime($event.target.value)"></label>
          </div>
          <p v-if="preview.targets[i].expired">已截止，不占用资源。</p>
          <p v-else-if="!preview.targets[i].invalid">按已知余额可分 {{ preview.targets[i].current }} 抽 · 含预计 {{ preview.targets[i].projected }} / {{ preview.targets[i].required }} 抽 · <b class="gap">预计缺口 {{ preview.targets[i].gap }} 抽</b></p>
        </div>

        <div class="heading">
          <h4>预计收入</h4>
          <button type="button" class="ui-button small-button" :disabled="draft.income.length >= 50" @click="draft.income.push({resource:'currency',amount:null,at:null})">添加收入</button>
        </div>
        <p>只计入未来至目标截止时预计到账的资源，现有余额保持不变。</p>
        <div v-for="(item,i) in draft.income" :key="i" class="entry">
          <div class="fields income">
            <div class="field">收入资源<MenuSelect v-model="item.resource" :label="'收入资源 ' + (i+1)" :options="resourceChoices" :disabled="busy"/></div>
            <label>数量<input v-model.number="item.amount" type="number" required min="1" max="100000000" inputmode="numeric"></label>
            <label class="time">预计到账时间<input type="datetime-local" min="1970-01-02T00:00" max="9999-12-30T23:59" required :value="localTime(item.at)" @input="item.at = parseTime($event.target.value)"></label>
            <button class="ui-button small-button ghost" type="button" :aria-label="'移除收入 ' + (i+1)" @click="draft.income.splice(i,1)">移除</button>
          </div>
          <p v-if="item.at && item.at <= clock" class="attention">已到期，不参与预计。</p>
        </div>
        <p v-if="problem" class="attention" role="status">{{ problem }}</p>
        <div class="actions end">
          <button type="button" class="ui-button" @click="reset">取消</button>
          <button type="submit" class="ui-button primary" :disabled="busy || !dirty || !!problem">{{ busy ? '保存中…' : '保存规划' }}</button>
        </div>
      </fieldset>
    </form>
    <DrawOdds v-if="rules && analyze" :rules="rules" :analyze="analyze" :plan="draft" :preview="preview"
      :busy="busy" :problem="problem" :clock="clock" :game="game" @calibrate="calibrate" />
    <div v-if="!editing && dirty" class="actions end">
      <p v-if="problem" class="attention" role="status">{{ problem }}</p>
      <button type="button" class="ui-button" :disabled="busy" @click="reset">取消校准</button>
      <button type="button" class="ui-button primary" :disabled="busy || !!problem" @click="save">保存保底校准</button>
    </div>
  </div>
</template>

<style scoped>
.planner {
  display:grid; gap:10px; min-width:0; container-type:inline-size;
  color:var(--text-muted); font-size:13px; line-height:1.55; overflow-wrap:anywhere;
  font-variant-numeric:tabular-nums;
}
.heading,.actions,.moon { display:flex; align-items:center; flex-wrap:wrap; gap:6px }
.heading { justify-content:space-between }
.heading b { color:var(--text); font-size:14px }
.actions.end { justify-content:flex-end; gap:10px; padding-top:6px }
.capacity { display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); border-radius:var(--radius-tile); padding:13px 0; background:var(--hover-bg) }
.capacity div { display:flex; align-items:baseline; align-content:space-between; flex-wrap:wrap; column-gap:4px; padding:0 clamp(7px,3cqi,20px) }
.capacity div + div { border-left:1px solid var(--border) }
.capacity span { width:100%; margin-bottom:4px }
.capacity strong { font-size:clamp(18px,4cqi,24px); color:var(--text); line-height:1.2; letter-spacing:-.02em }
.targets,.entry,fieldset { display:grid; gap:12px; grid-template-columns:minmax(0,1fr) }
.breakdown summary { cursor:pointer; color:var(--text-body); padding-block:6px }
.breakdown[open] { display:grid; gap:6px }
.targets > div { padding-top:12px; border-top:1px solid var(--border) }
.track { position:relative; height:7px; overflow:hidden; border-radius:9px; margin:8px 0; background:var(--control-track) }
.track i { position:absolute; inset:0 auto 0 0; border-radius:9px; background:var(--game-vivid,var(--accent)) }
.track i:first-child { opacity:.38 }
b.gap { color:var(--accent-strong); white-space:nowrap }
.attention { color:var(--warning,var(--text)) }
fieldset,form { margin:0; padding:0; border:0; min-width:0 }
fieldset > .heading { padding-top:12px; border-top:1px solid var(--border) }
h4 { margin:0; color:var(--text); font-size:15px }
.entry { padding:12px; border-radius:var(--radius-tile); background:var(--hover-bg); gap:9px }
.balances,.fields { display:grid; grid-template-columns:repeat(auto-fit,minmax(min(100%,125px),1fr)); gap:8px; align-items:end }
.fields { grid-template-columns:repeat(2,minmax(0,1fr)) }
.fields .time { grid-column:1/-1 }
.income button { justify-self:start }
label:not(.moon),.field { display:grid; gap:4px; min-width:0; color:var(--text-body) }
input:not([type=checkbox]) {
  min-width:0; width:100%; max-width:100%; min-height:var(--control-h,40px);
  border:1px solid var(--field-border,var(--border)); border-radius:var(--radius-control);
  background:var(--field-bg,var(--card-bg)); color:var(--text); padding:7px 10px; font-size:14px;
}
.moon { width:fit-content; min-height:36px; color:var(--text-body) }
.moon input { width:17px; height:17px; accent-color:var(--accent) }
@container (min-width:650px) {
  .fields { grid-template-columns:minmax(120px,1fr) minmax(130px,1fr) minmax(94px,.6fr) minmax(220px,1.3fr) }
  .fields.income { grid-template-columns:1fr 1fr minmax(220px,1.5fr) auto }
  .fields .time { grid-column:auto }
}
@container (max-width:359px) {
  .capacity { font-size:12px }
  .balances { grid-template-columns:repeat(2,minmax(0,1fr)) }
  .actions { gap:4px }
  .actions .small-button { padding-inline:8px }
}
@media(pointer:coarse) {
  input:not([type=checkbox]) { min-height:44px; font-size:16px }
}
</style>
