<script setup>
import { computed, onBeforeUnmount, ref, watch } from 'vue'
import { ChevronDownIcon, PlusIcon } from '@lucide/vue'
import { browserReader, wuwaPools } from '../../../history-ocr.js'
import { historyFrames } from '../../../history-video.js'
import { mergePages, uncertain } from '../../../nte-screenshots.js'
import { Button } from '@/components/ui/button'
import { Checkbox } from '@/components/ui/checkbox'
import { Input } from '@/components/ui/input'
import { Select, SelectContent, SelectGroup, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Spinner } from '@/components/ui/spinner'
import Notice from '@/components/Notice.vue'

/** Reads pictures or a recording of the in-game history on this device. The reader checks every uncertain row before a preview is asked for. */
const props = defineProps({ accountKey: { type: String, required: true }, busy: Boolean })
const emit = defineEmits(['preview', 'clear', 'draft'])
const IMAGES = ['image/png', 'image/jpeg', 'image/webp'], VIDEOS = ['video/webm', 'video/mp4', 'video/quicktime'], PAGES = 30, MIB = 1024 * 1024
const pages = ref([]), pool = ref(''), progress = ref(''), error = ref(''), agreed = ref(false), opened = ref(0), large = ref(false)
const merged = computed(() => mergePages(pages.value, pool.value, props.accountKey)), locked = computed(() => props.busy || !!progress.value)
let active = null
function reset() {
  active?.abort(); active = null
  for (const page of pages.value) URL.revokeObjectURL(page.url)
  pages.value = []; pool.value = error.value = progress.value = ''; agreed.value = false; opened.value = 0
}
onBeforeUnmount(reset)
watch(() => pages.value.length, count => emit('draft', count > 0))
// The agreement covers exactly what is on screen.
watch([pages, pool], () => { agreed.value = false; emit('clear') }, { deep: true })
watch(agreed, value => { if (!value) emit('clear') })
async function choose(event) {
  const files = [...event.target.files]
  event.target.value = ''
  if (!files.length || active) return
  const video = files.length === 1 && files[0].type.startsWith('video/')
  error.value = ''
  if (video && (files[0].size > 250 * MIB || !VIDEOS.includes(files[0].type))) { error.value = '请选择 MP4、WebM 或 MOV 录屏，最大 250 MiB。'; return }
  if (files.length + pages.value.length > PAGES || (!video && files.some(file => !IMAGES.includes(file.type) || file.size > 8 * MIB))) { error.value = '每批最多 30 张 PNG、JPEG 或 WebP，每张不超过 8 MiB。'; return }
  emit('clear')
  const job = active = new AbortController(), current = () => active === job
  let reader, number = 0
  try {
    progress.value = '正在准备识别'
    for await (const file of video ? historyFrames(files[0], job.signal, text => { if (current()) progress.value = text }) : files) {
      if (!current()) return
      if (pages.value.length >= PAGES) { error.value = '已经到 30 页的上限，请分段录制。可以先核对现有页面。'; break }
      progress.value = `正在识别第 ${++number} ${video ? '帧' : `张，共 ${files.length} 张`}`
      reader ||= await browserReader('wuwa', job.signal)
      const data = await reader.read(file)
      if (!current()) return
      pool.value ||= data.pool || ''
      pages.value.push({ ...data, url: URL.createObjectURL(file), label: file.name, ignore: false })
    }
  } catch (failure) { if (current()) error.value = (failure.name === 'Error' && /录屏|画面|截图/.test(failure.message) ? failure.message : '识别没有完成，请重新选择文件') + '。这一批已经停止，可以补选没有处理的图片，或清空后重试。' }
  finally { reader?.close(); if (current()) { active = null; progress.value = '' } }
}
const insert = (page, index) => page.rows.splice(index, 0, { name: '', timestamp: '', rank: '', type: '', kind: 'wuwa', confidence: 0 })
const change = (row, key, value) => { row[key] = value; row.checked = false }
const setNumber = (sheet, key, text) => { sheet[key] = text === '' ? null : Number(text) }
const poolName = id => wuwaPools[Number(id) - 1]
</script>
<template>
  <div class="flex flex-col gap-3">
    <p class="text-muted-foreground text-[13px]">一批只放同一个卡池，最多 30 页，请保留表头、时间和页码。录屏最长 90 秒、250 MiB，每页静停至少 2 秒，不要滚动。抽帧可能漏页。</p>
    <div class="flex flex-wrap items-center gap-2">
      <Button as="label" size="sm" variant="outline" :class="locked && 'pointer-events-none opacity-50'" class="focus-within:ring-ring/50 focus-within:ring-3">选择截图<input type="file" multiple accept="image/png,image/jpeg,image/webp" class="sr-only" :disabled="locked" @change="choose" /></Button>
      <Button as="label" size="sm" variant="outline" :class="locked && 'pointer-events-none opacity-50'" class="focus-within:ring-ring/50 focus-within:ring-3">选择录屏<input type="file" accept="video/mp4,video/webm,video/quicktime" class="sr-only" :disabled="locked" @change="choose" /></Button>
      <Button v-if="progress || pages.length" size="sm" variant="ghost" :disabled="busy" @click="reset">{{ progress ? '取消识别' : '清空' }}</Button>
    </div>
    <p v-if="progress" role="status" class="flex items-center gap-2"><Spinner />{{ progress }}</p>
    <Notice v-if="error" tone="error">{{ error }}</Notice>
    <fieldset v-if="pages.length" :disabled="locked" class="flex flex-col gap-3">
      <div class="flex flex-wrap items-center gap-3"><Select v-model="pool"><SelectTrigger size="sm" aria-label="这一批的卡池"><SelectValue placeholder="选择卡池" /></SelectTrigger><SelectContent><SelectGroup><SelectItem v-for="(name, index) in wuwaPools" :key="name" :value="String(index + 1)">{{ name }}</SelectItem></SelectGroup></SelectContent></Select><p>合并后 <b class="font-semibold">{{ merged.data.list.length }}</b> 条</p></div>
      <ul v-if="merged.notes.length" class="text-muted-foreground text-[13px]"><li v-for="note in merged.notes" :key="note">{{ note }}。</li></ul>
      <ul class="border-t"><li v-for="(sheet, index) in pages" :key="sheet.url" class="border-b py-2">
        <button type="button" class="focus-visible:ring-ring/50 flex min-h-9 w-full items-center gap-2 rounded-sm text-left outline-none focus-visible:ring-3 pointer-coarse:min-h-11" :aria-expanded="opened === index" @click="opened = opened === index ? -1 : index; large = false"><ChevronDownIcon class="size-4 shrink-0 transition-transform" :class="opened !== index && '-rotate-90'" aria-hidden="true" /><span class="min-w-0 flex-1 truncate">{{ sheet.label }}</span><span class="text-muted-foreground shrink-0 text-[13px]">第 {{ sheet.page || '?' }} 页，{{ sheet.ignore ? '已排除' : `${sheet.rows.length} 行` }}</span></button>
        <div v-if="opened === index" class="flex flex-col gap-3 py-2">
          <label class="flex items-center gap-2"><Checkbox v-model="sheet.ignore" />排除这一页</label>
          <template v-if="!sheet.ignore">
            <button type="button" class="focus-visible:ring-ring/50 rounded-md outline-none focus-visible:ring-3" :aria-label="large ? '缩小原图' : '放大原图'" @click="large = !large"><span class="block overflow-auto rounded-md border" :class="large ? 'max-h-[70dvh]' : ''"><img :src="sheet.url" alt="原始抽卡截图" :class="large ? 'max-w-none' : 'w-full'" /></span></button>
            <div class="grid grid-cols-2 gap-2 sm:grid-cols-3"><label v-for="[key, name] in [['page', '页码'], ['total', '总页数']]" :key="key" class="flex items-center gap-2 whitespace-nowrap">{{ name }}<Input inputmode="numeric" placeholder="未知" :model-value="sheet[key] ?? ''" @update:model-value="text => setNumber(sheet, key, text)" /></label><p v-if="sheet.pool && sheet.pool !== pool" class="text-destructive self-center text-[13px] max-sm:col-span-2">识别出的卡池是{{ poolName(sheet.pool) }}<Button size="sm" variant="link" @click="sheet.pool = ''">按这一批的卡池</Button></p></div>
            <ol><li v-for="(row, number) in sheet.rows" :key="number" class="border-b py-2">
              <div class="flex flex-wrap items-center justify-between gap-2"><span class="text-[13px]" :class="uncertain(row) && !row.ignore ? 'text-destructive' : 'text-muted-foreground'">第 {{ number + 1 }} 行，识别把握 {{ Math.round(row.confidence * 100) }}%{{ row.ignore ? '，已排除' : uncertain(row) ? '，请核对' : '' }}</span><label class="flex items-center gap-2 text-[13px]"><Checkbox v-model="row.ignore" />排除</label></div>
              <template v-if="!row.ignore"><div class="mt-2 grid grid-cols-2 gap-2"><Input aria-label="时间" maxlength="19" placeholder="2026-01-31 12:00:00" :model-value="row.timestamp" @update:model-value="text => change(row, 'timestamp', String(text).trim())" /><Input aria-label="名称" maxlength="100" placeholder="角色或武器名称" :model-value="row.name" @update:model-value="text => change(row, 'name', String(text))" />
                <Select :model-value="row.type || ''" @update:model-value="text => change(row, 'type', text)"><SelectTrigger size="sm" class="w-full" aria-label="物品类型"><SelectValue placeholder="物品类型" /></SelectTrigger><SelectContent><SelectGroup><SelectItem v-for="type in ['角色', '共鸣者', '武器']" :key="type" :value="type">{{ type }}</SelectItem></SelectGroup></SelectContent></Select>
                <Select :model-value="row.rank || ''" @update:model-value="text => change(row, 'rank', text)"><SelectTrigger size="sm" class="w-full" aria-label="星级"><SelectValue placeholder="星级" /></SelectTrigger><SelectContent><SelectGroup><SelectItem v-for="rank in ['5', '4', '3']" :key="rank" :value="rank">{{ rank }} 星</SelectItem></SelectGroup></SelectContent></Select></div>
                <label v-if="uncertain(row)" class="mt-2 flex items-center gap-2"><Checkbox v-model="row.checked" />已对照原图核对</label></template>
              <Button size="sm" variant="ghost" class="mt-1 px-0" @click="insert(sheet, number + 1)"><PlusIcon data-icon="inline-start" />在这一行后补一行</Button>
            </li></ol>
            <Button v-if="!sheet.rows.length" size="sm" variant="outline" class="self-start" @click="insert(sheet, 0)"><PlusIcon data-icon="inline-start" />补一行</Button><Button v-else size="sm" variant="ghost" class="self-start px-0" @click="insert(sheet, 0)"><PlusIcon data-icon="inline-start" />在页首补一行</Button>
          </template>
        </div>
      </li></ul>
      <ul v-if="merged.errors.length" class="text-destructive text-[13px]"><li v-for="message in merged.errors" :key="message">{{ message }}。</li></ul>
      <label class="flex items-start gap-2"><Checkbox v-model="agreed" class="mt-0.5" />我已核对角色、卡池、页码和每条记录。截图只作参考，不用来推算准确的垫抽。</label>
      <Button class="self-start" :disabled="!agreed || !!merged.errors.length" @click="emit('preview', merged.data)">预览这些记录</Button>
    </fieldset>
  </div>
</template>
