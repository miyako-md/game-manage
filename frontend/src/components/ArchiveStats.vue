<script setup>
import ArchivePortrait from './ArchivePortrait.vue'
import { computed } from 'vue'
import AppIcon from './AppIcon.vue'
import DonutChart from './DonutChart.vue'
import BarChart from './BarChart.vue'
import { vSectionTrack } from '../workspace-view.js'

const { vm } = defineProps({vm:Object})
const segments = computed(() => {
  const colors = ['var(--chart-4)','var(--chart-7)',vm.ak?'var(--game-vivid)':'var(--chart-1)','#8895a8']
  return [...Array.from({length:vm.meta.high-2},(_,i)=>vm.meta.high-i),'?'].flatMap((rank,i) =>
    vm.pool.counts[rank] ? [{label:rank==='?'?'未知':rank+' 星',value:vm.pool.counts[rank],color:rank==='?'?'var(--text-faint)':colors[i]}]:[])
})
const months = computed(()=>Object.entries(vm.pool.months).slice(-8).map(([key,value])=>({label:key.slice(2).replace('-','/'),value})))
function openDetails(){ vm.filters.pool=vm.pool.id;vm.filters.rank=String(vm.meta.high); vm.filters.month='';vm.filters.query='';vm.filters.page=1; vm.select('records') }
</script>
<template>
  <div v-if="vm.pool" class="db-stack">
    <nav v-section-track="vm.pool.id" class="pools" aria-label="统计卡池">
      <button v-for="p in vm.stats.pools" :key="p.id" :aria-pressed="p.id===vm.pool.id" @click="vm.poolId=p.id">
        <span class="db-title"><b>{{ p.label }}</b><AppIcon v-if="p.id===vm.pool.id" name="check" :size="16"/></span>
        <span class="numbers"><strong>{{ p.total }}</strong> 抽 <span>{{ vm.meta.high }}★　{{ p.high }}</span></span>
      </button>
    </nav>
    <div class="charts">
      <section class="db-card db-stack intervals">
        <div class="db-title"><h2>{{ vm.meta.high }} 星出货间隔</h2><button class="text-link" @click="openDetails">查看明细 <AppIcon name="arrow" :size="15"/></button></div>
        <dl class="metrics">
          <div><dt>记录内垫抽</dt><dd>{{ vm.pool.pity ?? '—' }}</dd></div>
          <div><dt>平均间隔</dt><dd>{{ vm.pool.average ?? '—' }}</dd></div>
          <div><dt>最短 / 最长</dt><dd>{{ vm.pool.min ?? '—' }} <i>/</i> {{ vm.pool.max ?? '—' }}</dd></div>
        </dl>
        <ol class="history">
          <li v-for="r in vm.pool.events.slice(0,vm.limit)" :key="r.id">
            <ArchivePortrait class="star" :game="vm.game" :row="r" :size="36"/>
            <span class="draw-name"><b>{{ r.name }}</b><small>{{ r.time.slice(0,10) }}</small></span>
            <span class="track"><i v-if="r.interval" :style="{width:(r.interval/vm.pool.max*100)+'%'}"></i></span>
            <b class="gap-number">{{ r.interval ? r.interval+' 抽':'未知' }}</b>
          </li>
        </ol>
        <p v-if="!vm.pool.high">这个卡池尚无已知的 {{ vm.meta.high }} 星记录。</p>
        <button v-if="vm.pool.high>vm.limit" class="text-link" @click="vm.limit+=20">再看 {{ Math.min(vm.pool.high-vm.limit,20) }} 条</button>
        <small>按已归档的先后顺序计算，首条出货和星级不明的区间不计入平均值。缺页会使间隔偏小。</small>
      </section>
      <div class="db-stack">
        <section class="db-card db-stack">
          <div class="db-title"><h2>星级分布</h2><span class="db-muted">{{ vm.pool.label }}</span></div>
          <DonutChart :key="vm.pool.id" :segments="segments" label="星级分布" :size="120" :stroke="14">
            <strong class="ring-count">{{ vm.pool.total }}</strong><small>总抽数</small>
          </DonutChart>
          <p v-if="vm.pool.unknown">{{ vm.pool.unknown }} 抽星级未知，已单独列出。</p>
        </section>
        <section class="db-card db-stack">
          <div class="db-title"><h2>每月抽数</h2><span class="db-muted">最近 {{ months.length }} 个有记录的月份</span></div>
          <BarChart :key="vm.pool.id" :items="months" label="每月抽数" :height="102" unit=" 抽" :highlight="months.length-1"/>
        </section>
        <section class="db-card rule">
          <h3>卡池说明</h3>
          <label v-if="!vm.ak && vm.pool.id!=='2' && vm.pool.pity!=null"><input type="checkbox" v-model="vm.confirmed"/>已核对上个五星至今连续且无遗漏</label>
          <p>{{ vm.rule }}</p>
        </section>
      </div>
    </div>
  </div>
</template>
<style scoped>
.pools { display:flex; gap:12px; overflow-x:auto; scrollbar-width:thin; padding-bottom:2px; scroll-snap-type:x proximity }
.pools button { scroll-snap-align:start; flex:1 0 min(220px,72%); min-width:0; display:grid; gap:8px; text-align:left; color:var(--text-body); background:var(--card-bg); border:1px solid var(--border); padding:16px 20px; border-radius:var(--radius-tile); font-size:14px; transition:background .16s,border-color .16s }
.pools button:focus-visible { outline-offset:-4px }
.pools button[aria-pressed=true],.pools button:hover { background:var(--game-tone); border-color:color-mix(in srgb,var(--game-accent) 55%,transparent); color:var(--game-accent) }
.numbers { display:flex; align-items:baseline; gap:6px; font-size:13px }
.numbers strong,.ring-count { font-size:27px; font-weight:600; letter-spacing:-.04em; line-height:1.15 }
.numbers span { margin-left:auto; font-weight:550 }
.charts { display:grid; grid-template-columns:minmax(0,1.38fr) minmax(335px,1fr); gap:16px; align-items:start }
.intervals { gap:14px }
.metrics { display:grid; grid-template-columns:1fr 1fr 1.2fr; background:var(--surface-soft); padding:15px; border-radius:var(--radius-tile); gap:8px }
.metrics dt { color:var(--text-muted); font-size:13px }
.metrics dd { font-size:clamp(20px,1.8vw,27px); font-weight:600; line-height:1.35; margin-top:4px; letter-spacing:-.03em }
.metrics div:first-child dd { color:var(--game-accent) }
.metrics i { color:var(--text-muted); font-size:15px; font-style:normal; font-weight:400 }
.history { padding:0; list-style:none }
.history li { display:grid; grid-template-columns:36px minmax(76px,1fr) minmax(44px,1.5fr) 52px; align-items:center; gap:12px; min-height:63px; padding:8px 0; border-bottom:1px solid var(--border) }
.history .star { border-radius:10px }
.history .draw-name { display:grid; line-height:1.5 }
.history .gap-number { text-align:right; font-size:13px; font-weight:600 }
.history .track { height:9px; overflow:hidden; border-radius:8px; background:var(--track) }
.history .track i { display:block; height:100%; min-width:2px; background:linear-gradient(90deg,var(--game-vivid),color-mix(in srgb,var(--game-vivid) 76%,white)); border-radius:8px }
.rule { display:grid; gap:8px }
.rule label { display:flex; gap:7px; align-items:center; font-size:13px; color:var(--text-body) }
.rule input { width:16px; height:16px; accent-color:var(--game-accent) }
@media(max-width:1090px){.charts{grid-template-columns:minmax(0,1fr)}}
@media(max-width:720px){
  .pools {gap:8px}
  .pools button{flex-basis:min(150px,calc(50% - 4px));padding:12px}
  .pools .numbers{gap:3px;font-size:12px;flex-wrap:wrap}
  .numbers strong{font-size:22px}
  .metrics{padding:12px;gap:4px}
  .metrics dt{font-size:12px}
  .history li{grid-template-columns:30px minmax(72px,1fr) minmax(32px,1.1fr) 46px;gap:7px}
  .history .star{width:30px;height:30px}
  .db-card :deep(.donut-chart){justify-content:center}
}
</style>
