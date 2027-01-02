<script setup>
import ArchivePortrait from './ArchivePortrait.vue'
import MenuSelect from './MenuSelect.vue'
import AppIcon from './AppIcon.vue'
const { vm }=defineProps({vm:Object})
const ranks=[{value:'',label:'全部星级'}, ...Array.from({length:vm.meta.high-2},(_,i)=>({value:String(vm.meta.high-i),label:(vm.meta.high-i)+' 星'})),{value:'?',label:'未知星级'}]
function reset(){ Object.assign(vm.filters,{pool:'',month:'',rank:'',query:'',page:1}) }
</script>
<template>
  <section class="db-card db-stack">
    <div class="db-title"><h2>逐抽明细 · {{ vm.filtered.length }}</h2><span class="db-muted">服务器时间 UTC{{ vm.profile.timezone>=0?'+':'' }}{{ vm.profile.timezone }} · 最新在前</span></div>
    <div class="db-actions filters">
      <label class="search"><AppIcon name="search" :size="17"/><input type="search" aria-label="搜索名称或卡池" placeholder="搜索名称或卡池" v-model="vm.filters.query"/></label>
      <MenuSelect v-model="vm.filters.pool" label="筛选卡池" :options="[{value:'',label:'全部卡池'},...vm.stats.pools.map(p=>({value:p.id,label:p.label}))]" />
      <MenuSelect v-model="vm.filters.rank" label="筛选星级" :options="ranks" />
      <MenuSelect v-model="vm.filters.month" label="筛选月份" :options="[{value:'',label:'全部月份'},...vm.months]" />
      <button class="text-link" @click="reset">重置</button>
    </div>
    <ol v-if="vm.rows.length">
      <li v-for="row in vm.rows" :key="row.id">
        <span class="db-tag" :class="{ rare:row.rank===vm.meta.high }">{{ row.rank ? row.rank+' ★' : '未知' }}</span>
        <b class="record-name"><ArchivePortrait :game="vm.game" :row="row" :size="32"/><span>{{ row.name }} <small v-if="row.isNew">首次获得</small></span></b>
        <span class="banner">{{ row.banner }}<small v-if="row.id.startsWith('manual:')"> · 补录</small></span>
        <time>{{ row.time }}</time>
      </li>
    </ol>
    <p v-else>没有符合条件的记录，试试重置筛选。</p>
    <div class="db-actions pages">
      <button class="ui-button small-button" :disabled="vm.filters.page===1" @click="vm.filters.page--">上一页</button>
      <span>{{ vm.filters.page }} / {{ vm.pages }}</span>
      <button class="ui-button small-button" :disabled="vm.filters.page===vm.pages" @click="vm.filters.page++">下一页</button>
    </div>
  </section>
</template>
<style scoped>
.search { position:relative; flex:1 1 170px; max-width:340px; color:var(--text-muted) }
.search svg { position:absolute; top:13px; left:12px }
.draw-book .search input[type=search]{padding-left:38px}
.filters>* { min-width:0; max-width:100% }
ol { padding:0; list-style:none }
.record-name { display:flex; align-items:center; min-width:0; gap:9px; overflow-wrap:anywhere }
li { display:grid; grid-template-columns:52px 1fr 1.2fr auto; align-items:center; gap:12px; padding:13px 4px; border-top:1px solid var(--border) }
li>.db-tag { text-align:center }
li>.rare { color:var(--stale-text); background:var(--stale-bg) }
time,.banner { color:var(--text-muted); font-size:13px }
.pages { justify-content:center }
@media(max-width:680px){
  li { grid-template-columns:45px minmax(0,1fr) auto; gap:2px 8px }
  li>.db-tag { grid-row:span 2; padding-inline:5px }
  .banner { grid-column:2; font-size:12px }
  time { grid-area:1/3/3/4; width:78px; text-align:right; font-size:12px }
  .search { flex-basis:100%;max-width:none }
}
</style>
