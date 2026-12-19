<script setup>
import { onBeforeUnmount, ref, shallowRef, watch } from 'vue'
import { drawPlanClient } from '../draw-plan-api.js'
import { createPlan } from '../draw-plan.js'
import DrawDeadlineInbox from './DrawDeadlineInbox.vue'
import DrawPlanEditor from './DrawPlanEditor.vue'

const props = defineProps({ game: {type:String, required:true}, owner: {type:String, required:true} })
const plan = shallowRef(null)
const rules = shallowRef(null)
function analyze(draft, pool, pulls, simulate) {
  return client.analyze(revision, draft, pool, pulls, simulate)
}
const busy = ref(false), saved = ref(false), dirty = ref(false), error = ref('')
let client, revision, generation = 0

function beforeLeave(event) {
  if (dirty.value) { event.preventDefault(); event.returnValue = true }
}
watch(dirty, changed => {
  saved.value = false
  if (changed) globalThis.window?.addEventListener?.('beforeunload', beforeLeave)
  else globalThis.window?.removeEventListener?.('beforeunload', beforeLeave)
}, {flush:'sync'})

async function transfer(draft) {
  if (!props.owner || busy.value) return
  const ticket = ++generation
  busy.value = true
  saved.value = false
  error.value = ''
  try {
    client ??= drawPlanClient(props.game)
    const response = draft ? await client.save(revision, draft) : await client.load()
    if (generation !== ticket) return
    revision = response.revision
    rules.value = response.rules
    plan.value = response.plan ?? createPlan(props.game)
    dirty.value = false
    saved.value = !!draft
  } catch (e) {
    if (generation !== ticket) return
    error.value = e.status === 409
      ? '规划或账号已变化，未覆盖原数据。请重新读取后再编辑。'
      : e.status === 422 ? '请检查资源数量、目标和时间是否有效。'
      : draft ? '未能确认保存结果。输入已保留，可重试保存或重新读取。'
      : '暂时无法读取规划，请确认角色授权有效后重试。'
  } finally {
    if (generation === ticket) busy.value = false
  }
}
function reload() {
  if (!dirty.value || window.confirm('重新读取会放弃未保存的修改，继续吗？')) transfer()
}
watch(() => [props.game, props.owner], () => {
  ++generation
  client = revision = undefined
  busy.value = dirty.value = saved.value = false
  error.value = ''
  plan.value = null
  rules.value = null
  transfer()
}, { immediate:true, flush:'sync' })
onBeforeUnmount(() => { ++generation; globalThis.window?.removeEventListener?.('beforeunload', beforeLeave) })
</script>

<template>
  <section v-if="owner" class="cap-card draw-planner" aria-label="抽卡规划">
    <div class="planner-heading">
      <h2>抽卡规划</h2>
      <span role="status">{{ busy ? (plan ? '正在保存…' : '正在读取…') : dirty ? '未保存，切换页面前请保存' : saved ? '已保存' : '' }}</span>
    </div>
    <p v-if="error" class="notice" role="alert">{{ error }} <button class="ui-button small-button" type="button" :disabled="busy" @click="reload">重新读取</button></p>
    <DrawPlanEditor v-if="plan" :key="owner" :game="game" :plan="plan" :rules="rules" :analyze="analyze" :busy="busy" @dirty="dirty = $event" @save="transfer" />
    <DrawDeadlineInbox v-if="plan && client?.reminders" :key="'reminder-' + owner" :api="client.reminders" />
  </section>
</template>

<style scoped>
.draw-planner { min-width:0; grid-column:1/-1 }
.planner-heading { display:flex; flex-wrap:wrap; align-items:center; justify-content:space-between; gap:6px; margin-bottom:12px }
.planner-heading h2 { margin:0; font-size:18px; color:var(--text) }
.planner-heading span { font-size:13px; color:var(--text-muted,var(--text-body)) }
</style>
