<script setup>
import { computed, ref, watch } from 'vue'
import ArchivePortrait from './ArchivePortrait.vue'
import AppIcon from './AppIcon.vue'

const props=defineProps({vm:{type:Object,required:true},region:{type:String,required:true}})
const local=computed(()=>props.vm.portal?.regions?.[props.region])
const stats=computed(()=>{
  const summary=props.vm.officialStats
  return local.value?.bound && summary?.region===props.region && summary.uid===local.value.uid ? summary : null
})
const removing=ref(false)
watch([()=>props.region,local],()=>{removing.value=false})
</script>
<template>
  <section class="rail-session" aria-label="星铁本机连接">
    <div class="rail-copy">
      <h3>{{ local?.bound ? '已保存本机连接 · UID '+local.uid : '用独立的 Edge 窗口连接官方页' }}</h3>
      <p v-if="vm.portal && !vm.portal.available">本机模式需要 Windows、Microsoft Edge 和项目的 qq-render 依赖。也可直接打开上方官方统计。</p>
      <p v-else-if="local?.bound">刷新时会核对登录状态，只读取官方页可确认的五星和垫抽。这里的数字不计入逐抽档案。</p>
      <p v-else>首次在官方窗口自行登录并选择角色。管家在本机单独保留这次浏览器会话，便于下次直接刷新。只有能核实 UID 和卡池时才会生成统计卡片。</p>
    </div>
    <div v-if="stats" class="rs-data">
      <p v-if="vm.profile && vm.profile.uid!==stats.uid">当前逐抽档案与官方统计的 UID 不同，两处数据分开显示。</p>
      <div v-if="stats.recent?.length" class="rs-recent">
        <h4>近期五星</h4>
        <ul>
          <li v-for="(item,index) in stats.recent" :key="index">
            <ArchivePortrait game="star_rail" :row="item" :size="42"/><span>{{ item.name }}</span>
          </li>
        </ul>
      </div>
      <div v-for="pool in stats.pools" :key="pool.label" class="rs-pool">
        <h4>{{ pool.label }}</h4>
        <div v-if="pool.pity!=null" class="rs-count"><strong>{{ pool.pity }}</strong> 抽<span>当前垫抽</span></div>
        <p v-else>暂无可确认的垫抽数</p>
        <ul v-if="pool.records?.length">
          <li v-for="(row,index) in pool.records" :key="index">
            <ArchivePortrait game="star_rail" :row="row" :size="30"/><span>{{ row.name }}</span><b>{{ row.count }} 抽</b>
          </li>
        </ul>
      </div>
    </div>
    <div v-if="vm.portal && !vm.busy" class="rs-controls">
      <template v-if="removing">
        <p>清除该区服的专用登录资料后，需要重新登录。保留逐抽档案和日常使用的 Edge 浏览器资料。</p>
        <button @click="removing=false">取消</button>
        <button class="remove" @click="vm.official('forget',region)">确认清除</button>
      </template>
      <template v-else>
        <button v-if="vm.portal.available" @click="vm.official('login',region)">
          <AppIcon name="user" :size="15"/>{{ local?.bound?'在官方窗口重新登录':'打开官方登录窗口' }}
        </button>
        <button v-if="local?.saved" @click="removing=true">清除本机连接</button>
      </template>
    </div>
  </section>
</template>
<style scoped>
.rail-session {font-size:14px; display:grid;gap:14px}
.rail-session h3 {font-size:16px}
.rail-session h4 {font-size:14px;font-weight:600;margin:0}
.rail-session p {margin:5px 0 0;color:var(--dc-muted);line-height:1.7;font-size:13px}
.rs-controls {display:flex;gap:9px;align-items:center;flex-wrap:wrap}
.rs-controls p {width:100%}
.rs-controls button {display:inline-flex;align-items:center;gap:6px;padding:7px 12px;font-size:13px;
  background:var(--dc-bg);color:var(--dc-ink);border:1px solid var(--dc-line);border-radius:9px;cursor:pointer}
.rs-controls button:hover {border-color:var(--dc-accent)}
.rs-controls button.remove {color:#d35b4e}
.rs-data {display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,230px),1fr));gap:12px}
.rs-recent,.rs-data>p {grid-column:1/-1}
.rs-data ul {list-style:none; margin:10px 0 0; padding:0; display:flex;gap:12px;flex-wrap:wrap}
.rs-data li {font-size:12px;display:flex;align-items:center;gap:7px}
.rs-recent li {flex-direction:column;text-align:center;width:64px}
.rs-pool {padding:16px;background:color-mix(in srgb,var(--dc-accent) 6%,transparent);border-radius:12px}
.rs-pool li {width:100%;color:var(--dc-muted)}
.rs-pool b {margin-left:auto;color:var(--dc-ink);white-space:nowrap}
.rs-count strong {font-size:30px;font-variant-numeric:tabular-nums}
.rs-count span {font-size:12px;margin-left:8px;color:var(--dc-muted)}
</style>
