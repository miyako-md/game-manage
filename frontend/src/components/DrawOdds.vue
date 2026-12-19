<script setup>
import { computed, ref, watch, onBeforeUnmount } from 'vue'
import { pools } from '../draw-plan.js'
import { percent } from '../draw-odds.js'

const props = defineProps({
  game:String, plan:Object, preview:Object, rules:Object, analyze:Function,
  busy:Boolean, problem:String, clock:Number,
})
const emit = defineEmits(['calibrate'])
const pool = ref(props.plan.targets.find(t => t.deadline > props.clock)?.pool ?? 'limited')
const rule = computed(() => props.rules[pool.value])
const state = computed(() => props.plan.pity?.[pool.value])
const goal = computed(() => rule.value.up == null ? '最高稀有度' : '当期 UP')
const available = computed(() => {
  const count = Math.min(500,props.preview.available[pool.value])
  return count - count % rule.value.step
})
const pulls = ref(available.value || 10)
const valid = computed(() => Number.isInteger(pulls.value) && pulls.value > 0 &&
  pulls.value <= 500 && pulls.value % rule.value.step === 0)
const pending = ref(false), result = ref(null), error = ref('')
const blocked = computed(() => props.busy || pending.value || !!props.problem || !valid.value)
function select(key) {
  if (key === pool.value) return
  pool.value = key
  pulls.value = available.value || 10
}
function change(field,value) {
  const updated = {...state.value,[field]:value}
  if (updated.used) updated.progress = 0
  emit('calibrate',pool.value,updated)
}
function toggle(checked) {
  const defaults = {pity:0,guaranteed:false,progress:0,used:false}
  emit('calibrate',pool.value,checked ? Object.fromEntries(rule.value.fields.map(k => [k,defaults[k]])) : null)
}
let sequence = 0
function clear() {
  sequence++
  pending.value = false
  error.value = ''
  result.value = null
}
const elapsed = computed(() => props.plan.targets.filter(t => t.deadline <= props.clock).length +
  props.plan.income.filter(i => i.at <= props.clock).length)
watch([pool,pulls,() => props.plan,elapsed], clear, {deep:true,flush:'sync'})
onBeforeUnmount(clear)
async function run(simulate) {
  if (blocked.value) return
  clear()
  const ticket = sequence
  pending.value = true
  try {
    const data = await props.analyze(props.plan,pool.value,pulls.value,simulate)
    if (sequence === ticket) result.value = data
  } catch (e) {
    if (sequence !== ticket) return
    error.value = e.status === 409 ? '规划已变化，请刷新页面后重试。'
      : e.status === 422 ? '请检查保底进度、目标和预计收入是否完整。' : '试算失败，请检查当前角色后重试。'
  } finally {
    if (sequence === ticket) pending.value = false
  }
}
</script>

<template>
  <section class="odds" aria-label="抽卡试算">
    <h3>保底、概率与抽卡模拟</h3>
    <div class="row">
      <button v-for="{key,label} in pools(game)" :key="key" type="button" class="ui-button small-button"
        :class="pool === key ? 'primary' : 'soft'" :aria-pressed="pool === key" @click="select(key)">{{ label }}</button>
    </div>
    <div>
      <b>最高稀有度每 {{ rule.hard }} 抽保底 · 基础概率 {{ percent(rule.base) }}</b>
      <p>{{ rule.note }} <a v-if="rule.source?.startsWith('https://')" :href="rule.source" target="_blank" rel="noopener noreferrer">规则来源</a></p>
    </div>
    <label class="row"><input type="checkbox" :disabled="busy" :checked="!!state" @change="toggle($event.target.checked)">手动校准本池</label>
    <div v-if="state" class="row">
      <label>{{ rule.step === 10 ? '上次出最高稀有度的十连后，已抽件数' : '距上次最高稀有度的抽数' }}
        <input type="number" min="0" :max="rule.hard-rule.step" :step="rule.step" :disabled="busy"
          :value="state.pity" @input="change('pity',$event.target.valueAsNumber)">
      </label>
      <label v-if="rule.fields.includes('guaranteed')" class="row">
        <input type="checkbox" :checked="state.guaranteed" :disabled="busy" @change="change('guaranteed',$event.target.checked)">上次已歪，下次必出 UP
      </label>
      <label v-if="rule.fields.includes('progress') && !state.used">{{ game === 'nte' ? '上次出 UP 的十连后，已抽件数' : '当期有效累计抽数' }}
        <input type="number" min="0" :max="rule.cap-rule.step" :step="rule.step" :disabled="busy"
          :value="state.progress ?? 0" @input="change('progress',$event.target.valueAsNumber)">
      </label>
      <label v-if="rule.fields.includes('used')" class="row">
        <input type="checkbox" :checked="state.used" :disabled="busy" @change="change('used',$event.target.checked)">当期首保已失效
      </label>
    </div>
    <p v-else>保底状态未知，按零进度试算。换池或抽卡后请及时校准。</p>
    <div class="row">
      <label>试算抽数（{{ rule.step }} 至 500）
        <input type="number" :min="rule.step" max="500" :step="rule.step" :value="pulls" @input="pulls = $event.target.valueAsNumber">
      </label>
      <button type="button" class="ui-button small-button soft" :disabled="!available" @click="pulls = available">带入现有 {{ available }} 抽</button>
    </div>
    <p>试算抽数只影响本池模拟与概率，不扣资源或更改目标。{{ rule.step === 10 ? '每次投入整十抽。' : '' }}{{ preview.uncertainPools[pool] ? '余额不全，仅计已知资源。' : '' }}</p>
    <div class="row">
      <button type="button" class="ui-button primary" :disabled="blocked" @click="run(false)">计算概率与目标</button>
      <button type="button" class="ui-button soft" :disabled="blocked" @click="run(true)">模拟抽卡</button>
    </div>
    <p v-if="problem || !valid || error || pending" role="status">{{ problem || (!valid ? '请按本池步长填写有效抽数。' : error || '正在试算…') }}</p>
    <template v-if="result">
      <div class="outcome" role="status">
        <div>{{ result.selected.pulls }} 抽至少一次{{ goal }} <strong>{{ percent(result.selected.probability) }}</strong></div>
        <p>下 {{ rule.step }} 抽获得{{ goal }}概率 {{ percent(result.selected.next) }} · 最高稀有度最多还需 {{ result.selected.remaining }} 抽</p>
        <p v-if="rule.up != null">{{ result.selected.targetRemaining == null ? '当前无 UP 硬保底' : 'UP 最多还需 ' + result.selected.targetRemaining + ' 抽' }}</p>
        <div v-if="result.simulation" class="sample">
          <b>本次模拟 {{ result.simulation.pulls }} 抽 · {{ result.simulation.hit ? '获得' : '未获得' }}{{ goal }}</b>
          <p>模拟结束后垫抽 {{ result.simulation.state.pity }} 抽{{ result.simulation.state.guaranteed ? ' · 下次最高稀有度必为 UP' : '' }}{{ result.simulation.state.used ? ' · 首保已失效' : '' }} · 单次随机结果仅供参考</p>
          <ol v-if="result.simulation.events.length">
            <li v-for="(event,i) in result.simulation.events" :key="i">第 {{ event.pull }} 抽 · {{ event.up == null ? '最高稀有度' : event.up ? 'UP' : '非 UP' }}</li>
          </ol>
        </div>
      </div>
      <template v-if="result.targets.length">
        <h3>多目标决策 <span v-if="result.joint != null">· 全部达成约 {{ percent(result.joint) }}</span></h3>
        <p>按规划优先级分配含预计收入的固定预算，假设每个目标分属不同期，结余不转用。同池后续目标按先前成功、下期零进度估算。常驻仅计算任一最高稀有度。每个目标最多试算 500 抽。</p>
        <div v-for="item in result.targets" :key="item.index" class="target">
          <b>{{ item.index + 1 }}. {{ item.name }} · {{ rules[item.pool].label }}</b>
          <div>当前 {{ item.current }} 抽 · 预计 {{ item.projected }} / {{ item.required }} 抽 · {{ percent(item.probability) }} <span v-if="item.uncertain">（余额不全）</span></div>
          <progress :value="item.probability" max="1" :aria-label="item.name + ' 达成概率'"></progress>
          <p>{{ item.reset ? '新池零进度' : item.calibrated ? '已校准' : '未校准，按零进度' }} · {{ item.advice }}</p>
          <p v-if="item.targetRemaining != null">保底预算 {{ item.targetRemaining }} 抽</p>
        </div>
      </template>
      <p v-else>在规划中添加未截止的目标，即可按优先级比较达成概率。</p>
    </template>
  </section>
</template>

<style scoped>
.odds { display:grid; gap:10px; grid-template-columns:minmax(0,1fr); border-top:1px solid var(--border); padding-top:14px; color:var(--text-body); overflow-wrap:anywhere }
h3,b { margin:0; color:var(--text) }
h3 { font-size:15px }
p { margin:0; color:var(--text-muted); line-height:1.6 }
.row { display:flex; flex-wrap:wrap; gap:8px; align-items:center }
label { min-height:34px }
input[type=number] { display:block; width:112px; margin-top:4px; padding:7px 10px; background:var(--field-bg,var(--card-bg)); color:var(--text); border:1px solid var(--border); border-radius:var(--radius-control); font-size:15px }
input[type=checkbox] { width:17px; height:17px; margin:0; accent-color:var(--accent) }
.outcome { padding:12px; background:var(--hover-bg); border-radius:var(--radius-tile) }
strong { font-size:21px }
strong,a,h3 span { color:var(--accent-strong) }
.sample,.target { padding-top:8px; border-top:1px solid var(--border) }
.sample { margin-top:8px }
ol { display:flex; flex-wrap:wrap; gap:4px 12px; max-height:140px; padding:0; margin:4px 0; overflow:auto; list-style:none }
progress { width:100%; height:8px; accent-color:var(--game-vivid,var(--accent)) }
</style>
