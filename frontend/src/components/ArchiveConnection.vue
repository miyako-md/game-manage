<script setup>
import { computed, ref, watch } from 'vue'
import { useWarpView, warpSites as portal } from '../use-warp-view.js'
import AppIcon from './AppIcon.vue'
import ArchiveRailSummary from './ArchiveRailSummary.vue'

const { vm } = defineProps({vm:{type:Object,required:true}})
const pass=vm.passport, auth=pass.state
const channel = role => role.channel==='official' ? '官服' : 'B 服'
const confirming=ref(false)
const { site, address, region, generation, loading, opened, screen, scale, show } = useWarpView()
const native=ref(false)
const bound=computed(()=>vm.portal?.regions?.[region.value]?.bound)
function localSession() {
  remember(region.value)
  opened.value=false
  native.value=!native.value
  if (native.value) vm.official('status',region.value)
}
function updateStats() {
  opened.value=false
  native.value=true
  vm.official('refresh',region.value)
}
function view(id=region.value) {
  if (!Object.hasOwn(portal,id)) return
  native.value=false
  show(id)
  remember(id)
}
function remember(id) {
  if (!vm.cloud) {
    try { localStorage.setItem('game-manager:warp-region',id) } catch { /* storage blocked */ }
  }
}
if (!vm.ak && !vm.cloud) {
  try { if (localStorage.getItem('game-manager:warp-region')==='os') region.value='os' } catch { /* no storage */ }
}
watch(()=>auth.saved,()=>{confirming.value=false})
</script>

<template>
  <section class="draw-connect" :aria-label="vm.ak?'明日方舟授权管理':'官方跃迁统计'">
    <div class="dc-row">
      <span class="dc-badge"><AppIcon :name="vm.ak?'shield':'star'" :size="21"/></span>
      <div class="dc-caption">
        <h2 v-if="vm.ak">
          <template v-if="auth.saved">{{ auth.saved.display_name }}<small>{{ channel(auth.saved) }} · UID {{ auth.saved.uid }}</small></template>
          <template v-else>鹰角通行证</template>
        </h2>
        <h2 v-else>官方跃迁统计<small>{{ site.label }} · {{ site.title }}</small></h2>
        <p v-if="!vm.ak && bound">UID {{ vm.portal.regions[region].uid }} · 已保存本机连接</p>
        <p v-else-if="!vm.ak">在管家里查看五星和垫抽，数据由官方页面展示。</p>
        <p v-else-if="auth.unavailable">无法读取加密授权，请检查密钥或文件权限。原有档案仍可查阅。</p>
        <p v-else-if="auth.stale">原通行证已退出或变更，请重新连接。</p>
        <p v-else-if="!auth.saved">首次授权后，点一次即可更新官网近 90 天的逐抽记录。</p>
        <p v-else-if="vm.profile && vm.profile.uid!==auth.saved.uid">刷新后将切换到上方授权 UID，当前档案会保留。</p>
        <p v-else>{{ auth.saved.source==='reuse'?'沿用本机终末地授权':'已绑定明日方舟' }} · 按卡池增量归档，官网可能延迟约 30 分钟。</p>
      </div>
      <div v-if="vm.ak" class="dc-group">
        <button v-if="auth.open" type="button" :disabled="!!vm.busy" @click="pass.close">取消授权</button>
        <template v-else-if="confirming">
          <button type="button" @click="confirming=false">取消</button>
          <button type="button" class="dc-danger" :disabled="!!vm.busy" @click="pass.forget">确认解除</button>
        </template>
        <template v-else>
          <button v-if="auth.saved && !auth.stale" type="button" class="dc-primary" :disabled="!!vm.busy" @click="pass.refresh"><AppIcon name="refresh" :size="16"/>刷新寻访记录</button>
          <button type="button" :class="{'dc-primary':!auth.saved || auth.stale}" :disabled="!!vm.busy || auth.unavailable" @click="pass.open">{{ !auth.saved?'登录授权':auth.stale?'重新授权':'切换授权' }}</button>
          <button v-if="auth.saved" type="button" class="dc-quiet" :disabled="!!vm.busy" @click="confirming=true">解除</button>
        </template>
      </div>
      <div v-else class="dc-group">
        <select class="dc-region" aria-label="官方跃迁统计区服" :value="region" :disabled="!!vm.busy" @change="opened?view($event.target.value):region=$event.target.value">
          <option v-for="(r,id) in portal" :key="id" :value="id">{{ r.label }}</option>
        </select>
        <button v-if="bound && !opened" type="button" class="dc-primary" :disabled="!!vm.busy" @click="updateStats"><AppIcon name="refresh" :size="16"/>刷新五星和垫抽</button>
        <button type="button" :class="{'dc-primary':!bound || opened}" :disabled="!!vm.busy" @click="view()"><AppIcon :name="opened?'refresh':'arrow'" :size="16"/>{{ opened?'刷新跃迁统计':'打开官方统计' }}</button>
        <button v-if="!opened" type="button" class="dc-quiet" :disabled="!!vm.busy" @click="localSession">{{ native?'收起':bound?'管理连接':'本机连接' }}</button>
        <button v-if="opened" type="button" class="dc-quiet" @click="opened=false">收起</button>
      </div>
    </div>
    <p v-if="vm.ak && confirming" class="dc-extra">仅解除管家里的明日方舟授权，已归档的记录、规划和终末地登录都会保留。</p>
    <div v-else-if="vm.ak && auth.open" class="dc-extra">
      <template v-if="auth.stage==='choose'">
        <h3>连接你的明日方舟角色</h3>
        <p>扫码后请在手机上确认登录。选择角色时，管家会将鹰角通行证授权加密保存在本机，用于你主动发起的寻访查询。只在信任的设备上授权。</p>
        <div class="dc-group dc-buttons">
          <button type="button" class="dc-primary" :disabled="!!vm.busy" @click="pass.begin(false)">森空岛扫码</button>
          <button v-if="auth.reuse" type="button" :disabled="!!vm.busy" @click="pass.begin(true)">沿用本机终末地通行证</button>
        </div>
        <p v-if="auth.reuse">沿用时仅保存关联，终末地退出或换号后需要重新连接。</p>
      </template>
      <template v-else-if="auth.stage==='roles'">
        <h3>选择角色并刷新寻访记录</h3>
        <p>只连接选中的游戏 UID。再次授权会替换原连接，历史档案分别保留。</p>
        <div class="dc-group dc-buttons">
          <button v-for="role in auth.roles" :key="role.channel+role.uid" class="dc-role" type="button" :disabled="!!vm.busy" @click="pass.bind(role)">
            <span><b>{{ role.display_name }}</b><small>{{ channel(role) }} · UID {{ role.uid }}</small></span><AppIcon name="arrow" :size="16"/>
          </button>
        </div>
      </template>
      <div v-else-if="auth.qr" class="dc-scan">
        <img :src="auth.qr" width="176" height="176" alt="森空岛扫码登录二维码" />
        <div aria-live="polite">
          <h3>{{ auth.stage==='scanned'?'已扫码，请在森空岛确认':'使用森空岛 App 扫码' }}</h3>
          <p>仅在本人设备查看，勿转发二维码。确认后会列出可连接的明日方舟角色。</p>
        </div>
      </div>
    </div>
    <ArchiveRailSummary v-else-if="!vm.ak && native" :vm="vm" :region="region" class="dc-extra" />
    <div v-else-if="!vm.ak && opened" class="dc-extra dc-live">
      <div class="dc-screen" ref="screen" :style="{'--frame-scale':scale}">
        <iframe :key="generation" referrerpolicy="no-referrer" :title="site.title+'官方跃迁记录统计'" :src="address"
          sandbox="allow-forms allow-scripts allow-same-origin allow-popups allow-popups-to-escape-sandbox allow-storage-access-by-user-activation"
          @load="loading=false"></iframe>
      </div>
      <aside>
        <h3>{{ loading?'正在载入官方页…':site.title+' · '+site.label }}</h3>
        <p class="dc-url">{{ site.host }}</p>
        <p>首次在官方页登录，后续可直接刷新。账号跟随当前浏览器的官方登录状态，切换管家账号不会退出游戏账号。</p>
        <p>官方统计覆盖六类卡池，最近五星汇总最多显示 15 项，通常延迟 1 至 2 小时。查看时请核对当前游戏角色。</p>
        <p>这里只展示官方统计，管家无法读取登录信息或跨站写入逐抽明细。下方档案另行统计。</p>
        <p>若页面空白或反复提示登录，浏览器可能限制了跨站登录。</p>
        <a :href="address" target="_blank" rel="noopener noreferrer">在新标签打开官方页 <AppIcon name="arrow" :size="14"/></a>
      </aside>
    </div>
  </section>
</template>
<style scoped>
.draw-connect {
  --dc-muted:var(--text-muted); --dc-accent:var(--game-accent); --dc-line:var(--card-border);
  --dc-bg:var(--card-bg); --dc-ink:var(--text); --dc-on:var(--game-tone);
  font-size:14px; line-height:1.5; color:var(--dc-ink); min-width:0; overflow-wrap:anywhere;
  background:var(--dc-bg); border:1px solid var(--dc-line); border-radius:var(--radius-card,16px);
  padding:clamp(15px,1.65vw,22px); box-shadow:var(--card-shadow); margin-bottom:16px; container-type:inline-size
}
.dc-row,.dc-group,.dc-scan {display:flex; align-items:center; gap:12px; flex-wrap:wrap}
.dc-caption {min-width:0; flex:1 1 255px}
.dc-badge {display:grid; place-items:center; width:40px; height:40px; border-radius:13px;
  color:var(--dc-accent);background:color-mix(in srgb,var(--dc-accent) 12%,transparent)}
.draw-connect h2,.draw-connect h3 {display:flex; flex-wrap:wrap; gap:3px 12px; align-items:baseline; font-size:16px; line-height:1.5; font-weight:650}
.draw-connect p,.draw-connect small {font-size:13px; line-height:1.65; color:var(--dc-muted); font-weight:400}
.draw-connect p {margin:3px 0 0}
.dc-group {gap:8px}
.dc-group :is(button,select) {
  display:inline-flex; align-items:center; justify-content:center; gap:6px; background:var(--dc-bg); color:var(--dc-ink);
  border:1px solid var(--dc-line); border-radius:10px; padding:7px 12px; font-size:13px;
  font-family:inherit; font-weight:550; min-height:37px; cursor:pointer; max-width:100%
}
.dc-group select {padding-right:7px;width:auto;min-width:80px}
.dc-group :is(button,select):hover {border-color:var(--dc-accent)}
.dc-group :is(button,select):focus-visible,.dc-live a:focus-visible {outline:2px solid var(--dc-accent); outline-offset:3px}
.dc-group button:disabled {opacity:.55; cursor:wait}
.dc-group .dc-danger {color:#ca493e}
.dc-group .dc-quiet {padding-inline:5px; background:none; border-color:transparent; color:var(--dc-muted)}
.dc-group .dc-primary {color:var(--accent-ink,white); background:var(--accent-fill,#276963); border-color:transparent}
.dc-group .dc-primary:hover {filter:brightness(1.07)}
.draw-connect .dc-extra {margin-top:15px; border-top:1px solid var(--dc-line); padding-top:15px}
.dc-buttons {margin-top:12px}
.dc-group .dc-role {text-align:left; min-width:min(220px,100%); justify-content:space-between}
.dc-role small {display:block}
.dc-scan img {border-radius:12px; image-rendering:pixelated}
.dc-scan>div {flex:1 1 190px}
.dc-live {display:grid; grid-template-columns:minmax(0,508px) minmax(180px,1fr); gap:clamp(18px,3vw,46px)}
.dc-live aside {max-width:28rem; padding:10px 0}
.dc-live p {margin:12px 0}
.dc-live .dc-url {font-size:12px; margin:0; letter-spacing:.02em}
.dc-live a {display:inline-flex;align-items:center;gap:6px;color:var(--dc-accent);font-size:13px;text-underline-offset:3px}
.dc-screen {position:relative;border-radius:12px;overflow:hidden;background:#13141c;height:clamp(600px,75vh,840px)}
.dc-screen iframe {position:absolute;top:0;left:0;display:block;border:0;width:calc(100% / var(--frame-scale));height:calc(100% / var(--frame-scale));
  transform-origin:0 0;transform:scale(var(--frame-scale));max-width:none;max-height:none}
@container (max-width:720px) {
  .dc-live {grid-template-columns:minmax(0,1fr)}
  .dc-live aside {max-width:none; padding:0}
  .dc-caption {flex-basis:calc(100% - 55px)}
  .dc-screen {width:min(510px,100%);margin:auto}
}
@container (max-width:450px) {
  .dc-screen {width:calc(100% + 30px);margin-inline:-15px;border-radius:0;height:clamp(520px,70vh,710px)}
  .dc-scan {justify-content:center;text-align:center}
  .dc-scan h3 {justify-content:center}
  .dc-row>.dc-group {width:100%;gap:6px}
  .dc-group :is(button,select) {padding-inline:9px}
  .dc-group .dc-primary {flex:auto}
}
</style>
