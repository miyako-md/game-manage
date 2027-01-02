<script setup>
import { ref, watch } from 'vue'
import MenuSelect from './MenuSelect.vue'
import AppIcon from './AppIcon.vue'
import { vGlide } from '../motion.js'

const { vm }=defineProps({vm:Object})
const modes = { file:'记录文件', ...(vm.ak?{}:{link:'临时链接'}), manual:'截图或补录' }
const categories = [{value:'',label:'按文件识别，未知池分开统计'},{value:'normal',label:'标准寻访'},{value:'classic',label:'中坚寻访'}]
const pools = [...vm.meta.priority.map(value=>({value,label:vm.meta.pools[value]})),...(vm.ak?[{value:'other',label:'限定或其他独立寻访'}]:[])]
const fileInput=ref(), shotInput=ref(), dragging=ref(false), deleting=ref(false)
const previewPane=ref(null), fileChoices=ref(null)
// On a phone a selected file can reveal the UID picker below the bottom bar.
watch(() => vm.choices, options => {
  const panel = fileChoices.value
  if (options?.length > 1 && panel && panel.getBoundingClientRect().bottom > window.innerHeight - 88)
    panel.scrollIntoView({ block:'center', behavior:'instant' })
}, { flush:'post' })
watch(()=>vm.profile,()=>{deleting.value=false})
watch(()=>vm.preview,p=>{
  const el=previewPane.value
  if (p && el?.getBoundingClientRect?.().bottom>window.innerHeight-96)
    el.scrollIntoView({block:'center',behavior:'instant'})
},{flush:'post'})
function pick(e,handler){
  const files=Array.from(e.target.files || [])
  e.target.value=''
  if (files.length) handler(e.target.multiple?files:files[0])
}
function drop(e){
  dragging.value=false
  if(e.dataTransfer.files.length!==1){vm.error='请一次选择一份记录文件';return}
  vm.openFile(e.dataTransfer.files[0])
}
function changeMode(id) {
  if (vm.busy || vm.mode===id) return
  if (vm.manual.trim() && !window.confirm('切换方式会清除未导入的补录内容，继续吗？')) return
  clearInput()
  vm.mode=id;vm.link='';vm.note='';vm.error='';deleting.value=false
}
function clearInput() {
  vm.resetInput()
  vm.uid=vm.profile?.uid || ''
  vm.zone=vm.profile?.timezone ?? 8
}
function confirmImport() {
  if (vm.planEdited && vm.profile && vm.profile.uid!==vm.preview?.doc.uid &&
      !window.confirm('导入后将切换游戏 UID，当前未保存的规划会被清空，继续吗？')) return
  vm.confirmImport()
}
</script>
<template>
  <div class="db-two">
    <section class="db-card db-stack">
      <div class="db-title"><h2>导入{{ vm.meta.action }}记录</h2><span class="db-tag">本机存储</span></div>
      <nav class="segmented modes" v-glide aria-label="导入方式">
        <button v-for="(label,id) in modes" :key="id" :aria-pressed="vm.mode===id" :disabled="!!vm.busy" @click="changeMode(id)">{{ label }}</button>
      </nav>
      <fieldset class="db-stack" :disabled="!!vm.busy">
        <template v-if="vm.mode==='file'">
          <input ref="fileInput" hidden type="file" aria-label="抽卡 JSON 文件" accept=".json,application/json" @change="pick($event,vm.openFile)"/>
          <button class="drop" :class="{dragging}" @click="fileInput.click()" @dragover.prevent="dragging=true" @dragleave="dragging=false" @drop.prevent="drop">
            <AppIcon name="plus" :size="24"/><b>{{ vm.filename || '选择或拖入 JSON 文件' }}</b>
            <small>{{ vm.meta.formats }} · 最大 8 MiB</small>
          </button>
          <div v-if="vm.filename" ref="fileChoices" class="db-stack options">
            <label v-if="vm.choices.length>1" class="db-field">选择文件中的 UID
              <MenuSelect v-model="vm.uid" :options="[{value:'',label:'请选择 UID'},...vm.choices]" label="文件内 UID" :disabled="!!vm.busy"/>
            </label>
            <label v-else-if="!vm.choices.length" class="db-field">文件未标识账号，请填写游戏 UID
              <input v-model.trim="vm.uid" inputmode="numeric" maxlength="20" placeholder="填写官网所选角色的 UID"/>
            </label>
            <label v-if="vm.ak" class="db-field">缺少分类时按哪一类归档
              <MenuSelect v-model="vm.category" :options="categories" label="缺省寻访分类" :disabled="!!vm.busy"/>
            </label>
            <button v-if="!vm.preview" class="ui-button primary" :disabled="!vm.uid" @click="vm.previewFile">预览记录</button>
          </div>
          <div v-if="vm.canLink" class="link-file">
            <div class="db-actions">
              <button v-if="vm.handle" class="ui-button small-button primary" @click="vm.associate('read')"><AppIcon name="refresh" :size="15"/>从关联文件更新预览</button>
              <button class="ui-button small-button" @click="vm.associate('pick')">{{ vm.handle?'更换文件':'关联逐抽文件并预览' }}</button>
              <button v-if="vm.handle" class="text-link" @click="vm.associate('forget')">解除关联</button>
            </div>
            <p>只读关联{{ vm.handle?'了 '+vm.handle.name:'所选文件' }}。在原工具里更新同一文件，再点更新预览即可。</p>
          </div>
          <p v-else>当前浏览器不支持记住文件，更新后重新选择即可。</p>
        </template>
        <template v-else-if="vm.mode==='link'">
          <label class="db-field">本人官方跃迁记录链接
            <input type="password" v-model="vm.link" autocomplete="off" maxlength="8192" spellcheck="false" placeholder="粘贴有效的 HTTPS 链接" @keydown.enter.prevent="vm.readLink"/>
          </label>
          <p>链接含临时授权，请勿转发。仅在本机向官方逐池查询，不会保存链接。失效时需重新取得，也可改用文件或截图。</p>
          <button class="ui-button primary" :disabled="!vm.link.trim()" @click="vm.readLink">读取并预览</button>
        </template>
        <template v-else>
          <div class="options">
            <label class="db-field">游戏 UID<input v-model.trim="vm.uid" inputmode="numeric" maxlength="20" placeholder="填写游戏 UID"/></label>
            <label class="db-field">记录卡池<MenuSelect v-model="vm.manualPool" :options="pools" label="补录卡池" :disabled="!!vm.busy"/></label>
            <label v-if="vm.manualPool==='other'" class="db-field">本期名称<input v-model="vm.banner" maxlength="60" placeholder="请区分不同期次"/></label>
            <label v-if="!vm.ak" class="db-field">服务器时区（UTC 偏移小时）<input v-model.number="vm.zone" type="number" min="-12" max="14" step="1"/></label>
          </div>
          <div class="db-actions"><input ref="shotInput" hidden type="file" multiple aria-label="抽卡记录截图" accept="image/png,image/jpeg,image/webp" @change="pick($event,vm.recognize)"/>
            <button class="ui-button" @click="shotInput.click()">识别截图</button><small>也可在下方输入框按 Ctrl+V 粘贴截图</small></div>
          <p>按从新到旧的页序选择同池截图，最多 30 张，每张不超过 8 MiB，合计不超过 64 MiB。图片只在浏览器中处理。</p>
          <label class="db-field">按从旧到新输入，每行一抽，时间、星级、名称之间用空格分开
            <textarea rows="6" v-model="vm.manual" @paste="vm.pasteScreenshots" :placeholder="vm.ak?'2026-08-21 12:00:00 6 能天使':'2026-08-21 12:00:00 5 希儿'"></textarea>
          </label>
          <p>请核对名称、时间、星级和十连顺序，补全标为 ? 的星级。同秒的记录请一次录完，避免与其他来源重复。</p>
          <button class="ui-button primary" @click="vm.previewRows" :disabled="!vm.uid || !vm.manual.trim()">预览补录</button>
        </template>
      </fieldset>
      <div v-if="vm.preview" ref="previewPane" class="preview db-stack" aria-live="polite">
        <div class="db-title"><h3>预览 · UID {{ vm.preview.doc.uid }}</h3><b>共 {{ vm.preview.doc.records.length }} 抽</b></div>
        <div class="counts"><span>新增 <b>{{ vm.preview.added }}</b></span><span>重复 <b>{{ vm.preview.duplicates }}</b></span><span>冲突 <b>{{ vm.preview.conflicts }}</b></span></div>
        <small v-if="vm.preview.added_sample?.length">本次新增 · 最近 {{ vm.previewSample.length }} 抽</small>
        <small v-for="(r,i) in vm.previewSample" :key="i">{{ r.time }} · {{ r.banner }} · {{ r.rank ?? '?' }}★ {{ r.name }}</small>
        <p v-if="vm.preview.warning">{{ vm.preview.warning }}</p>
        <p v-if="vm.preview.conflicts" role="alert">同一流水内容不一致，或同一时间存在不同来源。已保留原档案，请核对记录后重试。</p>
        <p v-else-if="!vm.preview.added">这些记录都已归档，无需重复导入。</p>
        <p v-if="vm.conflictTimes.length">冲突时间共 {{ vm.conflictTimes.length }} 处，{{ vm.conflictTimes.slice(0,3).join('、') }}{{ vm.conflictTimes.length>3?' 等':'' }}。为避免拆开十连，可跳过这些时间的整组记录。</p>
        <div class="db-actions">
          <button v-if="vm.preview.added && vm.skipCount && vm.skipCount<vm.preview.doc.records.length" class="ui-button" :disabled="!!vm.busy" @click="vm.skipConflicts">跳过同秒 {{ vm.skipCount }} 抽并重新预览</button>
          <button v-if="!vm.preview.conflicts && vm.preview.added" class="ui-button primary" :disabled="!!vm.busy" @click="confirmImport">确认导入 {{ vm.preview.added }} 抽</button>
          <button class="ui-button" :disabled="!!vm.busy" @click="vm.preview=null">取消预览</button>
        </div>
      </div>
    </section>
    <div class="db-stack">
      <section class="db-card db-stack">
        <h2>如何更新记录</h2>
        <template v-if="vm.ak">
          <p>首次通过森空岛扫码并选定角色，之后直接点「刷新寻访记录」。也可以沿用本机已登录的终末地通行证。</p>
          <p>如需手动备份，在浏览器的用户脚本管理器中安装官网助手，登录鹰角个人中心并确认角色，然后重新打开寻访页。</p>
          <p>点「导出所有分类」，再选择下载的 JSON 文件。助手只翻阅官网可见记录，不读取登录凭据。</p>
          <div class="db-actions"><a class="ui-button small-button" href="/arknights-history.user.js" target="_blank" rel="noopener noreferrer">获取官网助手</a><a href="https://ak.hypergryph.com/user/headhunting" target="_blank" rel="noopener noreferrer">打开官网寻访页 ↗</a></div>
        </template>
        <template v-else>
          <p>查看五星和垫抽，点「打开官方统计」即可。需要完整逐抽记录时，可以导入 UIGF 4 或关联 gacha-list 文件。多账号文件会先让你选择 UID。</p>
          <p>没有可用文件时，可在游戏里打开跃迁记录，用截图补录。已有官方记录链接时也可直接在本机读取。</p>
          <div class="db-actions"><a href="https://uigf.org/zh/standards/uigf.html" target="_blank" rel="noopener noreferrer">UIGF 格式说明 ↗</a></div>
        </template>
      </section>
      <section class="db-card db-stack">
        <h2>备份与管理</h2>
        <template v-if="vm.profile">
          <p>UID {{ vm.profile.uid }} · {{ vm.stats.total }} 抽。通用备份含已保存的规划，请妥善保管。</p>
          <div class="db-actions"><button class="ui-button" @click="vm.download()"><AppIcon name="download" :size="16" />导出备份</button><button v-if="!vm.ak" class="ui-button" @click="vm.download(true)">导出 UIGF</button></div>
          <button v-if="!deleting" class="text-link remove" @click="deleting=true">删除当前档案</button>
          <div v-else class="db-stack">
            <p>将删除 UID {{ vm.profile.uid }} 的全部 {{ vm.stats.total }} 抽和规划，已连接的授权会保留。请先导出备份，此操作无法撤销。</p>
            <div class="db-actions"><button class="ui-button" @click="deleting=false">取消</button><button class="ui-button remove" :disabled="!!vm.busy" @click="vm.remove">确认删除</button></div>
          </div>
        </template>
        <p v-else>导入后可按 UID 备份。建议定期保存，避免早期记录超出官方查询范围。</p>
      </section>
    </div>
  </div>
</template>
<style scoped>
fieldset { padding:0; border:none; margin:0 }
.modes { justify-self:start }
.drop { display:grid; gap:7px; place-items:center; min-height:150px; padding:24px 15px; color:var(--game-accent); background:color-mix(in srgb,var(--game-tone) 65%,var(--card-bg)); border:1px dashed var(--game-vivid); border-radius:var(--radius-tile); overflow-wrap:anywhere }
.drop:hover,.drop.dragging { background:var(--game-tone) }
.options { display:grid; gap:12px; grid-template-columns:repeat(auto-fit,minmax(min(100%,180px),1fr)); align-items:end }
.options :deep(.menu-select){width:100%;min-width:0}
.link-file {display:grid;gap:9px}
.preview { padding:16px; border-radius:var(--radius-tile); background:var(--surface-soft);gap:8px }
.counts { display:flex; flex-wrap:wrap; gap:14px; align-items:center }
.counts b { color:var(--game-accent); margin-left:4px; font-size:22px }
.remove { color:var(--danger); justify-self:start }
</style>
