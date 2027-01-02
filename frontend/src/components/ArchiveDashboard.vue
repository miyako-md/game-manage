<script setup>
import { computed, onMounted, provide, ref, watch } from 'vue'
import { archiveCovers } from '../archive-games.js'
import { useDrawArchive } from '../use-draw-archive.js'
import { vSectionTrack } from '../workspace-view.js'
import { vGlide } from '../motion.js'
import AppIcon from './AppIcon.vue'
import MenuSelect from './MenuSelect.vue'
import ArchiveStats from './ArchiveStats.vue'
import ArchiveImports from './ArchiveImports.vue'
import ArchiveRecords from './ArchiveRecords.vue'
import ArchiveConnection from './ArchiveConnection.vue'
import ArchivePlan from './ArchivePlan.vue'

const props = defineProps({ gameId:{type:String,required:true}, initialSection:String, demoOnly:Boolean, coverUrl:String, sampleProfile:Object })
const offlineTrial = props.demoOnly && globalThis.navigator?.onLine === false
const coverFailed = ref(offlineTrial)
provide('archivePrivateTrial', computed(() => offlineTrial || !!props.sampleProfile))
const emit = defineEmits(['section','changed'])
const vm = useDrawArchive(props.gameId, {
  initial:props.initialSection, changed:()=>emit('changed'), navigate:id=>emit('section',id),
  sample:props.demoOnly ? ()=>props.sampleProfile : undefined,
})
function updateFromFile() {
  vm.select('import')
  vm.mode='file'
  vm.associate('read')
}
function choose(uid) {
  if ((vm.planEdited || vm.preview || vm.manual.trim()) &&
      !window.confirm('切换 UID 会清空尚未保存的规划、补录内容和预览，继续吗？')) return
  vm.choose(uid)
}
function demo() {
  if ((vm.planEdited || vm.manual.trim() || vm.preview) &&
      !window.confirm('打开演示会清空尚未保存的内容，继续吗？')) return
  vm.showDemo()
}
if (props.demoOnly) watch(()=>props.sampleProfile,vm.showDemo,{immediate:true})
else onMounted(vm.reload)
</script>
<template>
  <section class="game-card draw-book" :data-archive="gameId">
    <header class="db-cover">
      <img referrerpolicy="no-referrer" v-if="!coverFailed" :src="coverUrl || archiveCovers[gameId]" alt="" fetchpriority="high" @error="coverFailed=true" />
      <div>
        <div class="db-eyebrow">{{ vm.meta.english }}</div>
        <h1>{{ vm.meta.title }}</h1>
        <div v-if="vm.profile" class="db-head-stats">
          <div><small>{{ sampleProfile?'文件内':'已归档' }}{{ vm.meta.action }}</small><strong>{{ vm.stats.total.toLocaleString('zh-CN') }}</strong> 抽</div>
          <div><small>{{ vm.meta.high }} 星{{ vm.ak?'干员':'物品' }}</small><strong>{{ vm.stats.high }}</strong> 个</div>
          <div><small>覆盖卡池</small><strong>{{ vm.stats.pools.length }}</strong> 类</div>
        </div>
        <p v-else>按卡池记录每次{{ vm.meta.action }}，为下一次{{ vm.meta.action }}留好预算。</p>
      </div>
    </header>
    <div class="detail-navigation">
      <nav v-glide v-section-track="vm.tab" class="detail-tabs segmented" aria-label="游戏数据分区">
        <button v-for="(label,id) in vm.tabs" :key="id" :aria-pressed="vm.tab===id" :class="{active:vm.tab===id}" @click="vm.select(id)">{{ label }}</button>
      </nav>
      <div class="db-actions">
        <template v-if="vm.demo"><span class="db-tag">{{ sampleProfile?'试读 · UID '+vm.profile.uid:'演示数据' }}</span><button v-if="!demoOnly" class="ui-button small-button" @click="vm.reload">退出演示</button></template>
        <template v-else-if="vm.profile">
          <MenuSelect v-if="vm.profiles.length>1" :model-value="vm.profile.uid" :options="vm.profiles.map(p=>({value:p.uid,label:'UID '+p.uid}))" label="切换 UID" :disabled="!!vm.busy" @update:model-value="choose" />
          <span v-else class="db-muted">UID {{ vm.profile.uid }}</span>
          <button v-if="vm.handle && vm.tab!=='import' && !vm.manual && !vm.preview" class="ui-button small-button" :disabled="!!vm.busy" @click="updateFromFile"><AppIcon name="refresh" :size="15"/>从关联文件更新</button>
          <button v-if="vm.tab!=='import'" class="ui-button small-button" @click="vm.select('import')"><AppIcon name="plus" :size="16"/>导入记录</button>
        </template>
      </div>
    </div>
    <div v-if="vm.busy" role="status" class="db-message"><span>{{ vm.busy }}…</span>
      <button v-if="vm.busy.includes('逐池') || vm.busy.includes('识别')" class="text-link" @click="vm.cancel">取消</button>
    </div>
    <div v-else-if="vm.error" role="alert" class="db-message db-error">{{ vm.error }}
      <button v-if="vm.tab!=='import' && !vm.hasDraft && !vm.passport.state.open" class="text-link" @click="vm.reload">重新读取</button>
      <button v-else class="text-link" @click="vm.error=''">关闭</button>
    </div>
    <div v-else-if="vm.note" role="status" class="db-message">{{ vm.note }}<button class="text-link" @click="vm.note=''">知道了</button></div>
    <ArchiveConnection v-if="!demoOnly && !vm.demo && (vm.tab==='gacha' || vm.tab==='import')" :vm="vm" />
    <ArchiveImports v-if="vm.tab==='import' && !vm.demo" :vm="vm" />
    <ArchivePlan v-else-if="vm.tab==='plan'" :vm="vm" />
    <div v-else-if="!vm.profile || vm.tab==='import'" class="db-card db-welcome">
      <span class="db-glyph"><AppIcon name="spark" :size="30" /></span>
      <template v-if="demoOnly">
        <h2>在游戏管家中导入{{ vm.meta.action }}记录</h2>
        <p v-if="vm.ak">在管家里用森空岛扫码，选定角色后即可刷新寻访记录。也可沿用已在本机登录的终末地通行证。</p>
        <p v-else>在管家里打开官方跃迁统计，登录后即可查看并刷新五星和垫抽。逐抽归档可用 UIGF、SRGF 或临时查询链接。</p>
        <p>也可以把记录页截图粘贴到补录框中。核对每一抽、重复项和冲突后，再确认导入。</p>
        <small>本页可点「试读 JSON」在本地查看一份文件。运行项目中的「启动游戏管家.bat」即可使用归档与备份功能。</small>
      </template>
      <template v-else-if="vm.demo"><h2>演示数据仅供查看</h2><p>退出演示后，可以导入你自己的{{ vm.meta.action }}记录。</p></template>
      <template v-else>
        <h2>建立你的{{ vm.meta.action }}档案</h2>
        <p>{{ vm.meta.intro }}</p>
        <div class="db-actions">
          <button class="ui-button" @click="vm.select('import')"><AppIcon name="plus" :size="16"/>导入记录</button>
          <button class="ui-button" :disabled="!!vm.busy" @click="demo">查看演示</button>
        </div>
        <small>{{ vm.meta.formats }} · 数据保存在本机</small>
      </template>
    </div>
    <ArchiveStats v-else-if="vm.tab==='gacha'" :vm="vm" />
    <ArchiveRecords v-else :vm="vm" />
  </section>
</template>

<style>
.draw-book { min-width:0; color:var(--text); font-size:14px; font-variant-numeric:tabular-nums; line-height:1.6; overflow-wrap:anywhere }
.draw-book :is(h1,h2,h3,p,ol,ul,dl,dd) { margin:0 }
.draw-book h2 { font-size:18px; line-height:1.45; font-weight:650; letter-spacing:-.02em }
.draw-book h3 { font-size:15px; font-weight:600 }
.draw-book small { color:var(--text-muted); font-size:12px }
.draw-book p,.draw-book .db-muted { color:var(--text-muted); font-size:13px }
.draw-book .db-cover { position:relative; isolation:isolate; overflow:hidden; min-height:clamp(175px,16vw,232px); display:flex; align-items:center; padding:clamp(22px,2.6vw,42px); margin-bottom:16px; color:white; background:linear-gradient(120deg,#0e2634,#387581 84%,#549393); border-radius:var(--radius-card); box-shadow:var(--card-shadow) }
.draw-book .db-cover img,.draw-book .db-cover::after { position:absolute; inset:0; width:100%; height:100%; z-index:-2; object-fit:cover; object-position:70% 40% }
.draw-book[data-archive=arknights] .db-cover img { object-position:64% 12% }
.draw-book .db-cover::after { content:''; z-index:-1; background:linear-gradient(90deg,rgba(4,22,29,.86) 0%,rgba(9,28,36,.55) 30%,transparent 68%) }
.draw-book[data-archive=star_rail] .db-cover { background:linear-gradient(120deg,#14142e,#30365e 72%,#624576) }
.draw-book[data-archive=star_rail] .db-cover img { object-position:54% 37% }
.draw-book[data-archive=star_rail] .db-cover::after { background:linear-gradient(90deg,#10122dcc,#17152d60 36%,transparent 66%) }
.draw-book .db-cover h1 { font-size:clamp(28px,2.6vw,42px); letter-spacing:-.035em; line-height:1.3; font-weight:700 }
.draw-book .db-cover p { color:#ffffffe6; margin-top:10px; font-size:14px }
.draw-book .db-eyebrow { color:#fff; font-size:11px; letter-spacing:.19em; font-weight:650; margin-bottom:5px; opacity:.87 }
.draw-book .db-head-stats { display:flex; gap:clamp(20px,2.6vw,44px); align-items:center; margin-top:18px; font-size:12px; line-height:1.2 }
.draw-book .db-head-stats small { display:block; color:#ffffffe6; margin-bottom:5px }
.draw-book .db-head-stats strong { font-size:clamp(24px,2.1vw,34px); font-weight:600; letter-spacing:-.03em }
.draw-book .db-card { background:var(--card-bg); border:1px solid var(--card-border); box-shadow:var(--card-shadow); border-radius:var(--radius-card); padding:clamp(16px,1.8vw,26px); min-width:0 }
.draw-book .db-stack { display:grid; gap:16px; min-width:0; grid-template-columns:minmax(0,1fr); align-content:start }
.draw-book .db-title,.draw-book .db-actions,.draw-book .db-message { display:flex; align-items:center; gap:10px; flex-wrap:wrap; min-width:0 }
.draw-book .db-title,.draw-book .db-message { justify-content:space-between }
.draw-book .db-title .db-muted { font-size:12px }
.draw-book .db-message { background:var(--game-tone); color:var(--game-accent); border-radius:var(--radius-well); padding:10px 16px; font-size:13px; margin-bottom:14px }
.draw-book .db-error { background:var(--danger-bg); color:var(--danger) }
.draw-book .db-tag { background:var(--game-tone); color:var(--game-accent); font-size:12px; font-weight:600; border-radius:var(--radius-chip); padding:4px 9px }
.draw-book .db-welcome { display:grid; gap:12px; justify-items:center; text-align:center; padding-block:clamp(26px,3.6vw,54px) }
.draw-book .db-welcome h2 { font-size:22px }
.draw-book .db-welcome p { max-width:380px; font-size:14px }
.draw-book .db-welcome .db-actions { justify-content:center; margin-block:8px }
.draw-book .db-glyph { display:grid; place-items:center; color:var(--game-accent); background:var(--game-tone); border-radius:20px; width:60px; height:60px; margin-bottom:6px }
.draw-book .db-field { display:grid; gap:6px; font-size:13px; color:var(--text-body); min-width:0 }
.draw-book :is(input:not([type=checkbox],[type=file]),textarea,select:not(.dc-region)) { display:block; min-width:0; max-width:100%; width:100%; color:var(--text); border:1px solid var(--field-border); background:var(--field-bg); border-radius:var(--radius-control); min-height:42px; font:inherit; padding:10px 12px }
.draw-book textarea { resize:vertical; line-height:1.6 }
.draw-book a:not(.ui-button) { color:var(--game-accent); text-underline-offset:3px }
.draw-book .db-two { display:grid; grid-template-columns:minmax(0,1.45fr) minmax(310px,1fr); gap:16px; align-items:start }
@media(max-width:1060px){ .draw-book .db-two { grid-template-columns:minmax(0,1fr) } }
@media(max-width:720px){
  .draw-book .db-cover { min-height:190px; padding:21px; margin-bottom:12px; align-items:end }
  .draw-book .db-cover img { object-position:80% 42% }
  .draw-book[data-archive] .db-cover::after { background:linear-gradient(0deg,#071523e6,transparent 85%),linear-gradient(90deg,#0916289e,transparent 90%) }
  .draw-book .db-head-stats { gap:clamp(12px,5vw,26px); flex-wrap:wrap }
  .draw-book .db-cover p { max-width:225px }
  .draw-book .detail-navigation>.db-actions { justify-content:space-between; padding:6px 2px 0 }
  .draw-book .detail-navigation>.db-actions:empty { display:none }
  .draw-book.game-card .detail-navigation nav.segmented { width:100%; scrollbar-width:none }
  .draw-book.game-card .detail-navigation nav.segmented button { font-size:13px; padding:5px 6px; flex:1 0 auto }
  .draw-book .ui-button { min-height:42px }
  .draw-book .db-stack { gap:12px }
}
</style>
