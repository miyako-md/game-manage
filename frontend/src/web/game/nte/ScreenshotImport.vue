<script setup>
import { computed, onBeforeUnmount, ref, watch } from 'vue'
import { FilmIcon, ImageUpIcon } from '@lucide/vue'
import { browserReader } from '../../../history-ocr.js'
import { historyFrames } from '../../../history-video.js'
import { poolLabel, resultLabel } from '../../../nte-gacha-api.js'
import { mergePages, pools, uncertain } from '../../../nte-screenshots.js'
import { Button } from '@/components/ui/button'
import { Checkbox } from '@/components/ui/checkbox'
import { Field, FieldLabel } from '@/components/ui/field'
import { Input } from '@/components/ui/input'
import { Spinner } from '@/components/ui/spinner'
import { ToggleGroup, ToggleGroupItem } from '@/components/ui/toggle-group'
import Notice from '@/components/Notice.vue'
import Choice from './Choice.vue'

/** Reads history pages from pictures or a recording, inside the browser. The reader corrects the rows; only those go to the preview. */
const props = defineProps({ busy: Boolean })
const emit = defineEmits(['preview', 'clear', 'draft'])
const PAGES = 30, PICTURE_MAX = 8 * 1024 * 1024, VIDEO_MAX = 250 * 1024 * 1024
const pages = ref([]), at = ref(0), pool = ref(''), progress = ref(''), error = ref(''), agreed = ref(false), large = ref(false)
const page = computed(() => pages.value[at.value]), merged = computed(() => mergePages(pages.value, pool.value)), locked = computed(() => props.busy || !!progress.value)
let job
function reset() {
  job?.abort(); job = null
  for (const entry of pages.value) URL.revokeObjectURL(entry.url)
  pages.value = []; at.value = 0; pool.value = error.value = progress.value = ''; agreed.value = false
}
onBeforeUnmount(reset)
watch([pages, pool], () => { agreed.value = false; emit('clear') }, { deep: true })
watch(agreed, value => { if (!value) emit('clear') })
watch(() => pages.value.length, count => emit('draft', count > 0))

async function choose(event) {
  const files = [...event.target.files]
  event.target.value = ''
  if (!files.length || job) return
  const video = files.length === 1 && files[0].type.startsWith('video/')
  error.value = ''
  if (video ? files[0].size > VIDEO_MAX || !['video/webm', 'video/mp4', 'video/quicktime'].includes(files[0].type) : false) { error.value = '请选择浏览器能播放的录屏，最大 250 MB。'; return }
  if (!video && (files.length + pages.value.length > PAGES || files.some(file => !['image/png', 'image/jpeg', 'image/webp'].includes(file.type) || file.size > PICTURE_MAX))) { error.value = '每批最多 30 张 PNG、JPEG 或 WebP，每张不超过 8 MB。'; return }
  emit('clear')
  const mine = job = new AbortController()
  let reader
  try {
    const stream = video ? historyFrames(files[0], mine.signal, text => { if (mine === job) progress.value = text }) : files
    let count = 0
    progress.value = '正在准备识别'
    for await (const file of stream) {
      if (mine !== job) return
      if (pages.value.length >= PAGES) { error.value = '已经有 30 页，请分段录制。可以先核对现有的页面。'; break }
      progress.value = `正在识别第 ${++count}${video ? ' 帧' : ` 张，共 ${files.length} 张`}`
      reader ||= await browserReader('nte', mine.signal)
      const data = await reader.read(file)
      if (mine !== job) return
      if (!pool.value && data.pool) pool.value = data.pool
      pages.value.push({ ...data, url: URL.createObjectURL(file), label: file.name, ignore: false })
    }
  } catch (failure) {
    if (mine === job) error.value = `${failure.name === 'Error' && /录屏|画面|截图/.test(failure.message) ? failure.message : '识别没有完成，请重新选择文件'}。这一批已经停止，请补选没有处理的截图，或清空后重试。`
  } finally {
    reader?.close()
    if (mine === job) { job = null; progress.value = '' }
  }
}
const number = value => value === '' || value == null ? null : Number(value)
function edit(row, field, value) { row[field] = value; row.checked = false }
function insert(index) { page.value.rows.splice(index, 0, { name: '', timestamp: '', rank: '', kind: '', confidence: 0 }) }
const kinds = computed(() => pool.value === 'Arc_MiracleBox' ? ['single_pull'] : ['dice', 'points_gift', 'sleeping_land', 'chase_reward'])
const usual = computed(() => pool.value === 'Arc_MiracleBox' ? 'single_pull' : 'dice')
function fillKinds() { for (const row of page.value.rows) if (!row.kind) Object.assign(row, { kind: usual.value, checked: false, confidence: 0 }) }
const open = entry => !entry.ignore && entry.rows.some(row => !row.ignore && uncertain(row) && !row.checked)
const names = [['', '请选择'], ...pools.map(id => [id, poolLabel(id)])]
</script>
<template>
  <div class="flex flex-col gap-4">
    <div class="text-muted-foreground max-w-prose"><p>请选同一角色、同一卡池的历史记录，最多 30 页，保留表头、时间和页码。图片和录屏只在这台设备上处理，预览时只提交记录的文字。</p><p class="mt-1">录屏最长 90 秒、最大 250 MB。每页停留至少 2 秒，避开动画和滚动，否则可能漏页。</p></div>
    <div class="flex flex-wrap gap-2"><Button v-for="[text, icon, accept, multiple] in [['选择截图', ImageUpIcon, 'image/png,image/jpeg,image/webp', true], ['选择录屏', FilmIcon, 'video/mp4,video/webm,video/quicktime', false]]" :key="text" as="label" variant="outline" class="has-focus-visible:ring-ring/50 cursor-pointer has-focus-visible:ring-3" :class="locked && 'pointer-events-none opacity-50'"><component :is="icon" data-icon="inline-start" />{{ text }}<input type="file" class="sr-only" :accept="accept" :multiple="multiple" :disabled="locked" @change="choose" /></Button><Button v-if="progress || pages.length" variant="ghost" :disabled="busy" @click="reset">{{ progress ? '取消识别' : '清空' }}</Button></div>
    <p v-if="progress" role="status" class="flex items-center gap-2"><Spinner />{{ progress }}</p>
    <Notice v-if="error" tone="error">{{ error }}</Notice>
    <fieldset v-if="pages.length" :disabled="locked" class="flex min-w-0 flex-col gap-4">
      <div class="flex flex-wrap items-end gap-x-6 gap-y-3"><Field class="w-52"><FieldLabel for="batch-pool">这一批的卡池</FieldLabel><Choice id="batch-pool" v-model="pool" label="这一批的卡池" size="default" wide :options="names" /></Field><p><b class="text-2xl font-semibold">{{ merged.data.records.length }}</b> 条，来自 {{ pages.filter(entry => !entry.ignore).length }} 页</p></div>
      <Notice v-if="merged.notes.length" title="请留意"><ul><li v-for="note in merged.notes" :key="note">{{ note }}</li></ul></Notice>
      <ToggleGroup :model-value="String(at)" type="single" variant="outline" size="sm" class="flex-wrap" aria-label="要核对的页" @update:model-value="value => { if (value) at = Number(value) }"><ToggleGroupItem v-for="(entry, index) in pages" :key="entry.url" :value="String(index)" class="px-2.5" :aria-label="`第 ${index + 1} 张，${entry.ignore ? '已排除' : open(entry) ? '有待核对的行' : '已核对'}`">{{ index + 1 }}<i v-if="open(entry)" class="bg-now size-1.5 rounded-full" aria-hidden="true" /></ToggleGroupItem></ToggleGroup>
      <div v-if="page" class="flex min-w-0 flex-col gap-4">
        <div class="flex flex-wrap items-center justify-between gap-2"><p class="min-w-0 font-medium [overflow-wrap:anywhere]">{{ page.label }}，{{ page.rows.length }} 行</p><label class="flex min-h-9 items-center gap-2"><Checkbox v-model="page.ignore" />排除这一页</label></div>
        <template v-if="!page.ignore">
          <button type="button" class="focus-visible:ring-ring/50 block w-full overflow-auto rounded-md border outline-none focus-visible:ring-3" :class="large ? 'cursor-zoom-out' : 'cursor-zoom-in'" :aria-label="large ? '缩小原图' : '放大原图'" @click="large = !large"><img :src="page.url" alt="原来的截图" :class="large ? 'max-w-none' : 'mx-auto max-h-72 max-w-full'" /></button>
          <div class="grid gap-3 sm:grid-cols-3"><Field><FieldLabel for="page-number">页码</FieldLabel><Input id="page-number" type="number" min="1" max="9999" inputmode="numeric" :model-value="page.page ?? ''" @update:model-value="value => page.page = number(value)" /></Field><Field><FieldLabel for="page-total">总页数</FieldLabel><Input id="page-total" type="number" min="1" max="9999" inputmode="numeric" :model-value="page.total ?? ''" @update:model-value="value => page.total = number(value)" /></Field><Field><FieldLabel for="page-pool">这一页的卡池</FieldLabel><Choice id="page-pool" :model-value="page.pool || ''" label="这一页的卡池" size="default" wide :options="[['', '按这一批的卡池'], ...names.slice(1)]" @update:model-value="value => page.pool = value" /></Field></div>
          <div class="flex flex-wrap gap-2"><Button size="sm" variant="outline" @click="insert(0)">在页首补一行</Button><Button v-if="pool && page.rows.some(row => !row.kind)" size="sm" variant="outline" @click="fillKinds">空缺的来源都填“{{ resultLabel(usual) }}”</Button></div>
          <ol class="border-t"><li v-for="(row, index) in page.rows" :key="index" class="flex flex-col gap-3 border-b py-3.5">
            <div class="flex flex-wrap items-center gap-x-4 gap-y-1"><b class="font-semibold">第 {{ index + 1 }} 行</b><span v-if="!row.ignore" class="text-[13px]" :class="uncertain(row) && !row.checked ? 'text-destructive' : 'text-muted-foreground'">{{ row.confidence ? `识别把握 ${Math.round(row.confidence * 100)}%，` : '' }}{{ row.checked ? '已核对' : uncertain(row) ? '内容不全或需要核对' : '请对照原图' }}</span><label class="ml-auto flex min-h-9 items-center gap-2"><Checkbox v-model="row.ignore" />排除</label></div>
            <div v-if="!row.ignore" class="grid gap-3 sm:grid-cols-3">
              <Field class="sm:col-span-2"><FieldLabel :for="`row-name-${index}`">奖励</FieldLabel><Input :id="`row-name-${index}`" maxlength="100" :model-value="row.name" @update:model-value="value => edit(row, 'name', value.trim())" /></Field>
              <Field><FieldLabel :for="`row-time-${index}`">时间</FieldLabel><Input :id="`row-time-${index}`" maxlength="19" placeholder="2026-01-01 08:00:00" :model-value="row.timestamp" @update:model-value="value => edit(row, 'timestamp', value.trim())" /></Field>
              <Field><FieldLabel :for="`row-kind-${index}`">来源</FieldLabel><Choice :id="`row-kind-${index}`" :model-value="row.kind || ''" :label="`第 ${index + 1} 行的来源`" size="default" wide :options="[['', '请选择'], ...kinds.map(kind => [kind, resultLabel(kind)])]" @update:model-value="value => edit(row, 'kind', value)" /></Field>
              <Field><FieldLabel :for="`row-rank-${index}`">品质</FieldLabel><Choice :id="`row-rank-${index}`" :model-value="row.rank || ''" :label="`第 ${index + 1} 行的品质`" size="default" wide :options="[['', '未知'], ['S', 'S'], ['A', 'A'], ['B', 'B']]" @update:model-value="value => edit(row, 'rank', value)" /></Field>
              <div class="grid grid-cols-2 gap-3"><Field v-if="row.kind === 'dice'"><FieldLabel :for="`row-roll-${index}`">点数</FieldLabel><Input :id="`row-roll-${index}`" type="number" min="1" max="6" inputmode="numeric" :model-value="row.roll ?? ''" @update:model-value="value => edit(row, 'roll', number(value))" /></Field><Field><FieldLabel :for="`row-count-${index}`">数量</FieldLabel><Input :id="`row-count-${index}`" type="number" min="1" inputmode="numeric" :model-value="row.quantity ?? ''" @update:model-value="value => edit(row, 'quantity', number(value))" /></Field></div>
            </div>
            <div class="flex flex-wrap items-center justify-between gap-2"><label v-if="!row.ignore && uncertain(row)" class="flex min-h-9 items-center gap-2 font-medium"><Checkbox :model-value="!!row.checked" @update:model-value="value => row.checked = value" />已对照原图核对</label><Button size="sm" variant="ghost" class="ml-auto" @click="insert(index + 1)">在下面补一行</Button></div>
          </li></ol>
        </template>
      </div>
      <Notice v-if="merged.errors.length" tone="warning" title="还不能预览"><ul><li v-for="text in merged.errors" :key="text">{{ text }}</li></ul></Notice>
      <label class="flex items-start gap-2.5"><Checkbox v-model="agreed" class="mt-0.5" /><span>我已经核对角色、卡池、页码和记录。截图没有官方流水编号，不用来计算精确的垫抽。</span></label>
      <Button class="self-start" :disabled="!agreed || !!merged.errors.length" @click="emit('preview', merged.data)">预览截图记录</Button>
    </fieldset>
  </div>
</template>
