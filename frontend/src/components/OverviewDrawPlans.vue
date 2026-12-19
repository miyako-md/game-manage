<script setup>
import { computed, ref, watch, onBeforeUnmount } from 'vue'
import { requestJson, isCloudMode } from '../http-client.js'
import { calculatePlan, pools } from '../draw-plan.js'
import { gameVars } from '../dashboard.js'
import { gameHref } from '../search-index.js'
import GameIcon from './GameIcon.vue'
import AppIcon from './AppIcon.vue'

const props = defineProps({
  cards: Array, entries: Object, snapshots: Object, user: String, refreshing: Object, now: Number,
})
const emit = defineEmits(['open'])
const providers = { wuthering_waves:'kuro', nte:'tajiduo', endfield:'hypergryph' }
const cloud = isCloudMode()
// Wuwa imports a private archive without a polled gacha capability.
const games = computed(() => props.cards.filter(c => c.game_id === 'wuthering_waves' || (providers[c.game_id] && c.capabilities?.includes('gacha'))))
function source(card) {
  const game = card.game_id
  if (cloud) {
    const entry = props.entries?.[game]
    const { account, role } = (game === 'endfield' ? entry?.sources?.hypergryph : entry) || {}
    if (!props.user || account?.provider !== providers[game] || account.state !== 'active'
      || !account.account_id || !role || !account.roles?.some(row => row.role_id === role)) return null
    return {
      path:'/api/accounts/' + encodeURIComponent(account.account_id) + '/roles/' + encodeURIComponent(role) + '/draw-plan',
      owner:[props.user, account.grant_id, account.version],
    }
  }
  const payload = props.snapshots[game]?.account?.payload
  const role = game === 'wuthering_waves' ? payload?.extra : payload
  if (!card.credentials_configured || card.expired || card.auth?.configured === false || !role?.role_id
    || (game === 'wuthering_waves' && !role.server_id)) return null
  return { path:'/api/' + (game === 'wuthering_waves' ? 'wuwa' : game) + '/draw-plan',
    owner:[role.role_id,role.server_id,role.channel] }
}
const state = ref({})
const tickets = new Map()
const sources = computed(() => Object.fromEntries(games.value.map(card => [card.game_id, source(card)])))
async function read(game) {
  const current = sources.value[game]
  const ticket = Symbol()
  tickets.set(game,ticket)
  if (!current) { delete state.value[game]; return }
  state.value[game] = { loading:true }
  try {
    const result = await requestJson(current.path,{timeoutMs:15000})
    if (tickets.get(game) !== ticket) return
    if (!result?.revision || !Object.hasOwn(result,'plan')) throw new Error()
    state.value[game] = { plan:result.plan }
  } catch {
    if (tickets.get(game) === ticket) state.value[game] = { error:true }
  }
}
watch(() => JSON.stringify(sources.value), (raw, previous) => {
  const prior = JSON.parse(previous || '{}')
  for (const game of Object.keys(providers)) {
    if (JSON.stringify(prior[game]) !== JSON.stringify(sources.value[game])) read(game)
  }
}, { immediate:true, flush:'sync' })
watch(() => Object.values(props.refreshing).some(Boolean), (busy, wasBusy) => {
  if (!busy && wasBusy) for (const game of Object.keys(sources.value)) read(game)
})
onBeforeUnmount(() => tickets.clear())

function remaining(deadline) {
  const minutes = Math.ceil((deadline - props.now) / 60000)
  const hours = Math.floor(minutes / 60)
  if (hours >= 24) return Math.floor(hours / 24) + ' 天 ' + hours % 24 + ' 小时'
  return (hours ? hours + ' 小时 ' : '') + minutes % 60 + ' 分钟'
}
const rows = computed(() => games.value.map(({game_id:game,display_name:name}) => {
  const { plan, error, loading } = state.value[game] || {}
  const row = { game, name, error, loading, linked:!!sources.value[game] }
  if (!plan) return row
  const { available, uncertainPools, targets } = calculatePlan(game,plan,props.now)
  const active = plan.targets.map((goal,i) => ({...goal,...targets[i]})).filter(g => !g.invalid && !g.expired)
  const goal = active[0]
  const urgent = active.filter(g => g.deadline - props.now <= 86400000).sort((a,b) => a.deadline - b.deadline)
  const options = pools(game)
  const capacity = options.map(({key,label}) => ({ label, value: (uncertainPools[key] ? '≥' : '') + available[key] }))
  return { ...row, goal, urgent, capacity, closed:!!targets.length,
    pool:options.find(o => o.key === goal?.pool)?.label }
}))
</script>

<template>
  <section v-if="rows.length" class="overview-plans" aria-labelledby="ov-plans-title">
    <h2 id="ov-plans-title">抽卡规划</h2>
    <p>各池按已校准余额独立估算，不可相加。缺口计入截止前预计收入，≥ 表示已知下限。</p>
    <div class="plan-list">
      <article v-for="row in rows" :key="row.game" :style="gameVars(row.game)" class="cap-card">
        <header>
          <GameIcon :game-id="row.game" :name="row.name" /><h3>{{ row.name }}</h3>
          <a v-if="row.linked" :href="gameHref(row.game,'gacha')" @click="event => { if (cloud) { event.preventDefault(); emit('open',row.game) } }">
            {{ row.capacity ? '查看规划' : '设置规划' }} <AppIcon name="arrow" :size="14"/>
          </a>
        </header>
        <p v-if="!row.linked">请先登录并刷新角色资料。</p>
        <p v-else-if="row.loading">正在读取规划…</p>
        <p v-else-if="row.error">规划读取失败。<button class="text-link" type="button" @click="read(row.game)">重试</button></p>
        <p v-else-if="!row.capacity">校准余额后即可查看可抽次数。</p>
        <template v-else>
          <dl aria-label="当前可抽次数">
            <div v-for="item in row.capacity" :key="item.label"><dt>{{ item.label }}</dt><dd><b>{{ item.value }}</b> 抽</dd></div>
          </dl>
          <template v-if="row.goal">
            <div class="goal"><strong>首要目标 · {{ row.goal.name }}</strong><span>{{ row.pool }}</span></div>
            <p>预算 {{ row.goal.required }} 抽 · 预计可分 {{ row.goal.projected }} 抽</p>
            <strong>{{ row.goal.gap ? '预计还差 ' + row.goal.gap + ' 抽' : '预计够用' }}</strong>
            <small v-if="row.goal.uncertain">（仅按已知余额）</small>
            <p v-if="!row.urgent.includes(row.goal)">距截止 {{ remaining(row.goal.deadline) }}</p>
            <p v-for="(target,i) in row.urgent" :key="i" class="urgent">即将截止 · {{ target.name }} · 剩 {{ remaining(target.deadline) }}</p>
          </template>
          <p v-else>{{ row.closed ? '已有目标均已截止' : '尚未设置目标' }}</p>
        </template>
      </article>
    </div>
  </section>
</template>

<style scoped>
.overview-plans { margin-top:28px; color:var(--text); overflow-wrap:anywhere }
h2,h3,p,dl,dd { margin:0 }
h2 { font-size:19px }
h3 { font-size:16px }
p,dt,dd,.goal span,small { font-size:13px; color:var(--text-muted); line-height:1.6 }
p { margin:5px 0 }
.plan-list { display:grid; grid-template-columns:repeat(auto-fit,minmax(min(100%,285px),1fr)); gap:14px; margin-top:12px }
article.cap-card { min-width:0; padding:16px; display:block }
header,.goal,a { display:flex; align-items:center; gap:8px }
header { margin-bottom:12px }
header > .game-icon { width:22px; height:22px; color:var(--game-vivid) }
a { margin-left:auto; font-size:13px; color:var(--accent); text-decoration:none; min-height:36px }
dl { display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:8px; padding-bottom:12px; margin-bottom:12px; border-bottom:1px solid var(--border) }
b { color:var(--text); font-size:21px; font-variant-numeric:tabular-nums }
.goal { justify-content:space-between; flex-wrap:wrap }
strong { font-size:14px }
.urgent { color:var(--warning-text); font-weight:600; background:var(--stale-bg); padding:7px 10px; border-radius:var(--radius-tile) }
</style>
