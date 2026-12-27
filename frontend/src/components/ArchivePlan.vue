<script setup>
const { vm }=defineProps({vm:Object})
const amounts = [['goal','目标抽数'],['currency','现有'+vm.meta.currency],['tickets',vm.meta.ticket],
  ['extra',vm.ak?'十连寻访凭证':'星轨通票'],['income','预计新增'+vm.meta.currency]]
</script>
<template>
  <div class="db-two">
    <form class="db-card db-stack" @submit.prevent="vm.savePlan">
      <h2>攒抽规划</h2>
      <div class="fields">
        <label class="db-field">目标名称<input v-model.trim="vm.plan.target" maxlength="40" placeholder="下一期活动"/></label>
        <label v-for="[key,title] in amounts" :key="key" class="db-field">{{ title }}
          <input type="number" v-model.number="vm.plan[key]" required :min="key==='goal'?1:0" step="1" max="100000000" inputmode="numeric"/>
        </label>
      </div>
      <p>每抽按 {{ vm.meta.unit }} {{ vm.meta.currency }}计算。{{ vm.ak ? '只计入目标池可用的凭证，源石不自动折算。':'只计算活动跃迁使用的星轨专票，普通星轨通票另计。' }}</p>
      <div class="db-actions">
        <button v-if="vm.profile && !vm.demo" class="ui-button primary" :disabled="!!vm.busy || !vm.estimate">保存规划</button>
        <p v-else>{{ vm.demo ? '本次试算不会保存。' : '可直接试算。导入记录后，可把规划保存到对应 UID。' }}</p>
      </div>
    </form>
    <section class="db-card db-stack">
      <h2>目标缺口</h2>
      <template v-if="vm.estimate">
        <div class="summary"><strong>{{ vm.estimate.gap }}</strong> 抽 <span>还需 {{ vm.estimate.missing.toLocaleString('zh-CN') }} {{ vm.meta.currency }}</span></div>
        <progress :value="Math.min(vm.estimate.future,vm.plan.goal)" :max="vm.plan.goal" aria-label="预计达成进度"></progress>
        <dl>
          <div v-for="[name,value] in [['现在可抽',vm.estimate.available],['计入预计收入',vm.estimate.future],['目标抽数',vm.plan.goal]]" :key="name"><dt>{{ name }}</dt><dd>{{ value }} 抽</dd></div>
          <div v-if="!vm.ak"><dt>常驻池可用通票</dt><dd>{{ vm.plan.extra }} 张</dd></div>
        </dl>
        <small>按手填余额估算。达成预算不代表一定获得目标。</small>
      </template>
      <p v-else>请输入整数。目标至少 1 抽，各项余额不能为负。</p>
    </section>
  </div>
</template>
<style scoped>
.fields { display:grid; grid-template-columns:repeat(auto-fit,minmax(min(100%,182px),1fr)); gap:14px }
.summary { display:flex; gap:6px; align-items:baseline; flex-wrap:wrap; color:var(--game-accent) }
.summary strong { font-size:42px; line-height:1; letter-spacing:-.04em }
.summary span { font-size:13px; color:var(--text-muted); margin-left:auto }
progress { appearance:none; width:100%; height:10px; border:none; border-radius:8px; overflow:hidden; accent-color:var(--game-vivid); background:var(--track) }
progress::-webkit-progress-bar { background:var(--track) }
progress::-webkit-progress-value { border-radius:8px; background:var(--game-vivid) }
dl div { display:flex; justify-content:space-between; padding:10px 0; border-bottom:1px solid var(--border) }
dt { color:var(--text-muted) } dd { font-weight:600 }
</style>
