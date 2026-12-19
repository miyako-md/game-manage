<script setup>
import { computed, ref, watch } from 'vue'
import MenuSelect from './MenuSelect.vue'
import { countText, periodStats } from '../gacha-analytics.js'

const props = defineProps({ data: Object, rarity: String, hint: String })
const selected = ref(''), month = ref(''), limit = ref(5)
const pools = computed(() => props.data?.pools || [])
const pool = computed(() => pools.value.find(p => p.id === selected.value) || pools.value[0])
const months = computed(() => {
  const keys = new Set([...Object.keys(pool.value.months), ...pool.value.events.map(e => e.time?.slice(0,7) || 'unknown')])
  return [{value:'', label:'全部月份'}, ...[...keys].sort().reverse().map(value => ({value, label:value === 'unknown' ? '月份未知' : value}))]
})
watch(pool, (current, previous) => {
  if (!current || previous?.id !== current.id || !months.value.some(m => m.value === month.value)) month.value = ''
})
watch([month, pool], () => { limit.value = 5 })
const stats = computed(() => periodStats(pool.value, month.value))
const updated = computed(() => {
  const raw = pool.value.updated_at || props.data.updated_at
  if (!raw) return '未知'
  if (!/(Z|[+-]\d\d:\d\d)$/.test(raw) || !Number.isFinite(Date.parse(raw))) return raw
  return new Date(raw).toLocaleString('zh-CN', {timeZone:'Asia/Shanghai',hour12:false}) + ' 北京时间'
})
</script>

<template>
  <section v-if="pool" class="draw-analysis" aria-label="分池统计">
    <div class="filters">
      <h3>分池统计</h3>
      <MenuSelect @update:model-value="selected = $event" :model-value="pool.id" label="统计卡池" :options="pools.map(p => ({value:p.id,label:p.label}))" />
      <MenuSelect v-model="month" label="统计月份" :options="months" />
    </div>
    <div class="metrics">
      <div><span>{{ month ? '当月' : '累计' }}抽数</span><strong>{{ countText(stats.total, pool.coverage) }}</strong></div>
      <div><span>已记录 {{ rarity }}</span><strong>{{ stats.events.length }}</strong></div>
      <div><span>平均间隔</span><strong>{{ stats.average ?? '—' }}</strong></div>
      <div><span>最短 / 最长</span><strong>{{ stats.min ?? '—' }} / {{ stats.max ?? '—' }}</strong></div>
    </div>
    <p>截至更新已垫 <b>{{ countText(pool.pity, pool.pity_status) }}</b> 抽<span v-if="pool.remaining != null"> · 距 {{ rarity }} 保底最多 {{ pool.remaining }} 抽</span><span v-if="pool.target_remaining != null"> · 距目标保底最多 {{ pool.target_remaining }} 抽</span></p>
    <p v-if="stats.missRate != null">可核实 UP 命中 {{ stats.hits }} / {{ stats.hits + stats.misses }} · 歪率 {{ stats.missRate }}% · 最长连歪 {{ stats.longest }} 次</p>
    <p class="fine">{{ pool.source }} · 更新于 {{ updated }}<br>{{ pool.note }} {{ hint }}</p>
    <div class="line-title"><b>{{ rarity }}时间线</b><span>有效间隔 {{ stats.count }} 段</span></div>
    <p class="fine">{{ data.timezone || '北京时间' }} · 间隔按出货月份统计，垫抽不随月份变化。缺少当期 UP 或继承依据时不推算目标保底及歪率。</p>
    <ol>
      <li v-for="(event, i) in stats.events.slice(0,limit)" :key="i">
        <span><b>{{ event.name || '未知物品' }}</b> {{ event.up === true ? 'UP' : event.up === false ? '非 UP' : '' }}<small>{{ event.time || '时间未知' }}</small></span>
        <span v-if="event.interval > 0">间隔 {{ event.interval }} 抽</span><span v-else class="fine">间隔未知</span>
      </li>
    </ol>
    <p v-if="!stats.events.length" class="fine">所选范围暂无 {{ rarity }} 记录</p>
    <button v-if="limit < stats.events.length" type="button" class="ui-button small-button" @click="limit += 20">查看更多（剩余 {{ stats.events.length - limit }}）</button>
  </section>
</template>

<style scoped>
.draw-analysis { min-width:0; display:grid; gap:10px; padding:clamp(12px,2vw,22px); margin-block:14px; background:var(--card-bg); border:1px solid var(--border); border-radius:var(--radius-card); color:var(--text); font-size:14px; line-height:1.55; overflow-wrap:anywhere }
.filters,.line-title,li { display:flex; align-items:center; justify-content:space-between; gap:8px }
.filters { flex-wrap:wrap }
.filters > * { min-width:0; max-width:100% }
h3,p,ol { margin:0; padding:0 }
h3 { margin-right:auto; font-size:16px }
.metrics { display:grid; grid-template-columns:repeat(auto-fit,minmax(min(100%,116px),1fr)); gap:8px; padding:12px; border-radius:var(--radius-tile); background:var(--hover-bg); font-variant-numeric:tabular-nums }
strong { display:block; font-size:21px; color:var(--text) }
.metrics > div:first-child strong { color:var(--game-vivid,var(--accent)) }
.fine,.metrics,.line-title span,small { color:var(--text-muted,var(--text-body)); font-size:13px }
.line-title { margin-top:6px }
li { padding:8px 0; border-top:1px solid var(--border) }
li::before { content:''; flex:none; width:7px; height:7px; border-radius:50%; background:var(--game-vivid,var(--accent)) }
li span:first-child { flex:1 }
small { display:block }
button { justify-self:center }
</style>
