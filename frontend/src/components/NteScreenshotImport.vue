<script setup>
import { computed, onBeforeUnmount, ref, watch } from 'vue'
import { isCloudMode, requestResponse } from '../http-client.js'
import { poolLabel, resultLabel } from '../nte-gacha-api.js'
import { mergePages, pools, uncertain } from '../nte-screenshots.js'

import { browserReader, wuwaPools } from '../history-ocr.js'
import { historyFrames } from '../history-video.js'

const props = defineProps({ busy:Boolean, accountKey:{type:String,default:''} })
const wuwa = computed(()=>!!props.accountKey)
const choices = computed(()=>wuwa.value ? wuwaPools.map((_,i)=>String(i+1)) : pools)
const label = id=>wuwa.value ? wuwaPools[+id-1] : poolLabel(id)
const emit = defineEmits(['preview','clear'])
const pages = ref([]), pool = ref(''), progress = ref(''), error = ref(''), agreed = ref(false)
const merged = computed(() => mergePages(pages.value, pool.value, props.accountKey))
const local = !isCloudMode() && !wuwa.value && ['localhost','127.0.0.1','[::1]'].includes(globalThis.location?.hostname)
let active
function reset() {
  active?.abort()
  active = null
  for (const page of pages.value) URL.revokeObjectURL(page.url)
  pages.value = []
  pool.value = error.value = progress.value = ''
  agreed.value = false
}
onBeforeUnmount(reset)
watch([pages,pool], () => { agreed.value = false; emit('clear') }, { deep:true })
watch(agreed, value => { if (!value) emit('clear') })

async function choose(event) {
  const files = [...event.target.files]
  event.target.value = ''
  if (!files.length || active) return
  const video = files.length===1 && files[0].type.startsWith('video/')
  error.value = ''
  if (video && (files[0].size>250*1024*1024 || !['video/webm','video/mp4','video/quicktime'].includes(files[0].type))) {
    error.value='请选择浏览器支持的录屏，最大 250 MiB'
    return
  }
  if (files.length + pages.value.length > 30 || !video && files.some(f => !['image/png','image/jpeg','image/webp'].includes(f.type) || f.size > 8388608)) {
    error.value = '每批最多 30 张 PNG、JPEG 或 WebP，每张不超过 8 MiB'
    return
  }
  emit('clear')
  const job = active = new AbortController()
  let reader
  try {
    const stream = video ? historyFrames(files[0], job.signal, value=>{ if (job===active) progress.value=value }) : files
    let i=0
    progress.value='正在准备离线识别…'
    for await (const file of stream) {
      if (active !== job) return
      if (pages.value.length>=30) {
        error.value='已达 30 页上限，请分段录制。可核对现有页面。'
        break
      }
      progress.value='正在本机识别 '+(++i)+(video ? ' 帧' : ' / '+files.length)
      let data
      if (local && !reader) {
        const res = await requestResponse('/api/nte/gacha/screenshot', {
          method:'POST', body:file, headers:{'Content-Type':file.type},
          mode:'same-origin', redirect:'error', signal:job.signal,
        })
        data = await res.json()
        if (active !== job) return
        if (res.status===503) data=null
        else if (!res.ok) { error.value = data.detail || '图片识别失败'; break }
      }
      if (!data) {
        reader ||= await browserReader(wuwa.value?'wuwa':'nte',job.signal)
        data = await reader.read(file)
      }
      if (active !== job) return
      if (!pool.value && data.pool) pool.value = data.pool
      pages.value.push({ ...data, url:URL.createObjectURL(file), label:file.name, ignore:false })
    }
  } catch (e) {
    if (active === job) error.value = e.name==='Error' && /录屏|画面|截图/.test(e.message) ? e.message : '无法完成识别，请检查本机服务或重新选择文件'
  } finally {
    reader?.close()
    if (active === job) {
      active = null
      progress.value = ''
      if (error.value) error.value += '。已停止此批处理，请补选失败和未处理的截图，或清空重试。'
    }
  }
}
function fillKinds(page) {
  for (const row of page.rows) {
    if (!row.kind) {
      row.kind = pool.value==='Arc_MiracleBox' ? 'single_pull' : 'dice'
      row.checked = false
      row.confidence = 0
    }
  }
}
function insert(page, index) {
  page.rows.splice(index, 0, {name:'', timestamp:'', rank:'', kind:wuwa.value?'wuwa':'', confidence:0})
}
function preview() {
  if (!agreed.value || merged.value.errors.length || progress.value) return
  emit('preview', merged.value.data)
}
</script>
<template>
  <div class="screen-import">

      <p>同一角色、同一池，最多 30 页。请保留表头、时间和页码。截图和录屏在本机处理，预览时仅提交记录字段。</p>
      <p>录屏最多 90 秒、250 MiB。每页静停至少 2 秒，避免动画和滚动，抽帧可能漏页。</p>
      <div class="controls">
        <label class="pick">选择历史截图<input type="file" multiple accept="image/png,image/jpeg,image/webp" :disabled="busy || !!progress" @change="choose"></label>
        <label class="pick">选择录屏<input type="file" accept="video/mp4,video/webm,video/quicktime" :disabled="busy || !!progress" @change="choose"></label>
        <button type="button" class="ui-button small-button" :disabled="busy" @click="reset">{{ progress ? '取消识别' : '清空记录草稿' }}</button>
      </div>
      <p v-if="progress" role="status">{{ progress }}</p>
      <p v-if="error" role="alert">{{ error }}</p>
      <fieldset v-if="pages.length" :disabled="busy || !!progress">
        <label>本批卡池 <select v-model="pool"><option value="">请选择</option><option v-for="p in choices" :key="p" :value="p">{{ label(p) }}</option></select></label>
        <strong>合并后 {{ (merged.data.records || merged.data.list).length }} 条</strong>
        <p v-for="note in merged.notes" :key="note" class="warning">{{ note }}</p>
        <details v-for="(page,index) in pages" :key="page.url" :open="index===0">
          <summary>{{ page.label }} · 第 {{ page.page || '?' }} 页 · {{ page.rows.length }} 行</summary>
          <label><input type="checkbox" v-model="page.ignore">排除此页</label>
          <template v-if="!page.ignore">
            <label class="original">
              <input type="checkbox"> 放大原图
              <img :src="page.url" alt="原始抽卡截图">
            </label>
            <div class="controls">
              <label>页码 <input type="number" v-model.number="page.page" min="1" max="9999"></label>
              <label>总页数 <input type="number" v-model.number="page.total" min="1" max="9999"></label>
              <label>识别卡池 <select v-model="page.pool"><option value="">按本批卡池</option><option v-for="p in choices" :key="p" :value="p">{{ label(p) }}</option></select></label>
            </div>
            <div class="controls">
              <button type="button" class="ui-button small-button" @click="insert(page,0)">在页首补录</button>
              <button v-if="!wuwa && pool && page.rows.some(r=>!r.kind)" type="button" class="ui-button small-button"
                @click="fillKinds(page)">本页空缺来源填为{{ pool==='Arc_MiracleBox'?'单次抽取':'计数投掷' }}</button>
            </div>
            <div class="record" v-for="(row,j) in page.rows" :key="j">
              <label><input type="checkbox" v-model="row.ignore">排除第 {{ j+1 }} 行</label>
              <template v-if="!row.ignore">
                <span :class="{warning:uncertain(row)}">文字置信度 {{ Math.round(row.confidence*100) }}% · {{ uncertain(row)?'信息不全或需核对':'请对照原图' }}</span>
                <label>时间 <input v-model.trim="row.timestamp" maxlength="19" placeholder="YYYY-MM-DD HH:mm:ss" @input="row.checked=false"></label>
                <label>奖励 <input v-model.trim="row.name" maxlength="100" @input="row.checked=false"></label>
                <label v-if="wuwa">物品类型 <select v-model="row.type" @change="row.checked=false"><option value="">请选择</option><option>角色</option><option>共鸣者</option><option>武器</option></select></label>
                <label v-else>来源 <select v-model="row.kind" @change="row.checked=false"><option value="">请选择</option><option v-for="kind in (pool==='Arc_MiracleBox'?['single_pull']:['dice','points_gift','sleeping_land','chase_reward'])" :key="kind" :value="kind">{{ resultLabel(kind) }}</option></select></label>
                <label>稀有度 <select v-model="row.rank" @change="row.checked=false"><option value="">未知</option><option v-for="s in (wuwa?['5','4','3']:['S','A','B'])" :key="s">{{ s }}</option></select></label>
                <label v-if="row.kind==='dice'">点数 <input type="number" min="1" max="6" v-model.number="row.roll" @input="row.checked=false"></label>
                <label v-if="!wuwa">数量 <input type="number" min="1" v-model.number="row.quantity" @input="row.checked=false"></label>
                <label v-if="uncertain(row)"><input type="checkbox" v-model="row.checked">已核对第 {{ j+1 }} 行</label>
              </template>
              <button type="button" class="ui-button small-button" @click="insert(page,j+1)">在此行后补录</button>
            </div>
          </template>
        </details>
        <p v-for="msg in merged.errors" :key="msg" class="warning">{{ msg }}</p>
        <label><input type="checkbox" v-model="agreed">我已核对当前角色、卡池、页码和记录。截图仅作参考，不计算精确垫抽。</label>
        <button type="button" class="ui-button small-button primary" :disabled="!agreed || !!merged.errors.length" @click="preview">预览截图记录</button>
      </fieldset>
  </div>
</template>
<style scoped>
.screen-import,fieldset,details[open]{display:grid;grid-template-columns:minmax(0,1fr);gap:12px;min-width:0}
fieldset{margin:0;padding:0;border:0}
.screen-import{font-size:14px;line-height:1.55}
p{margin:0}
.controls,.record{display:flex;align-items:center;flex-wrap:wrap;gap:10px}
.record,details{padding:10px;border:1px solid var(--border);border-radius:12px}
summary{overflow-wrap:anywhere;cursor:pointer;font-weight:600}
.original{min-width:0;max-width:100%;overflow:auto;max-height:260px}
img{display:block;width:100%;max-height:230px;object-fit:contain;cursor:zoom-in}
.original:has(input:checked) img{max-height:none;width:auto;max-width:none;cursor:zoom-out}
label,.controls,.record{min-width:0;max-width:100%}
input:not([type=checkbox]),select,.pick{padding:6px;border:1px solid var(--border);border-radius:8px;max-width:100%;min-height:36px;background:var(--card-bg);color:var(--text)}
input[type=number]{width:72px}
.pick{position:relative;cursor:pointer}
.pick:focus-within{outline:2px solid currentColor}
input[type=file]{position:absolute;inset:0;opacity:0;width:100%;cursor:pointer}
.warning,[role=alert]{color:var(--text);font-weight:600;background:var(--hover-bg);border-radius:8px;padding:8px}
</style>
