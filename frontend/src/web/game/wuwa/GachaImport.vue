<script setup>
import { nextTick, onBeforeUnmount, ref, watch } from 'vue'
import { useWuwaRequest } from '../../../wuwa-api.js'
import { cleanWuwaLink } from '../../../wuwa-clipboard.js'
import { gachaReason } from '../../../wuwa-gacha.js'
import { list, value } from '../../../wuwa-display.js'
import { Button } from '@/components/ui/button'
import { Checkbox } from '@/components/ui/checkbox'
import { Field, FieldDescription, FieldLabel } from '@/components/ui/field'
import { Input } from '@/components/ui/input'
import { Select, SelectContent, SelectGroup, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Sheet, SheetContent, SheetDescription, SheetHeader, SheetTitle } from '@/components/ui/sheet'
import { Spinner } from '@/components/ui/spinner'
import Notice from '@/components/Notice.vue'
import { confirm } from '@/app/confirm.js'
import { useWorkspace } from '@/app/workspace.js'
import LinkedFile from '@/tools/LinkedFile.vue'
import ScreenshotImport from './ScreenshotImport.vue'
import { KINDS, SOURCES, poolList, poolNames } from './gacha.js'

/**
 * Three ways in, one way through: the server answers every input with a preview, and only confirming that
 * preview writes. A changed input drops the preview that belonged to the old one. The authorization link
 * is a secret: it is cleared as soon as it is sent and never stored.
 */
const props = defineProps({ accountKey: { type: String, required: true } })
const open = defineModel('open', { type: Boolean }), emit = defineEmits(['imported'])
const MAX = 2 * 1024 * 1024
const url = ref(''), source = ref('json_import'), file = ref(null), picker = ref(null), latest = ref(false), continuous = ref(false), reading = ref(false), draft = ref(false)
const preview = ref(null), busy = ref(false), error = ref(''), result = ref(null)
let ticket = 0
const request = useWuwaRequest(() => props.accountKey, clear)
/** Drops the preview and makes the answer to an older input late. */
function invalidate() { if (preview.value || busy.value) request.cancel(); ticket++; preview.value = null; busy.value = false; error.value = '' }
function clearFile() { invalidate(); file.value = null; latest.value = continuous.value = false; if (picker.value) picker.value.value = '' }
function clear() { clearFile(); url.value = '' }
watch(open, now => { if (!now) { clear(); reading.value = draft.value = false } })
// Rows read from pictures were corrected by hand, so they never go without a question.
onBeforeUnmount(useWorkspace().guard(() => draft.value))
async function mayDrop() { return !draft.value || confirm({ title: '放弃识别的记录？', text: '已经识别和核对的截图记录不会保留。', action: '放弃' }) }
async function close(next) { if (next || await mayDrop()) open.value = next }
async function togglePictures() { if (reading.value && !await mayDrop()) return; reading.value = !reading.value; draft.value = false; clearFile() }
/** Runs one input to its preview. `prepare` gives the request body; what it throws is shown to the reader. */
async function show(kind, prepare) {
  invalidate()
  const mine = ticket
  busy.value = true
  try {
    const body = await prepare()
    if (mine !== ticket) return
    const answer = await request.run('gacha/preview', body)
    if (mine === ticket && answer) { preview.value = { ...answer, kind }; await nextTick(); result.value?.scrollIntoView?.({ block: 'nearest' }) }
  } catch (failure) { if (mine === ticket) error.value = failure.message || '内容格式无效，请检查后重试。' }
  finally { if (mine === ticket) busy.value = false }
}
function fromLink() { const link = url.value.trim(); url.value = ''; if (link) show('官方记录', () => ({ url: link })) }
function paste() {
  url.value = ''
  return show('官方记录', async () => {
    let text
    try { text = await navigator.clipboard.readText() } catch { throw new Error('无法读取剪贴板。请允许读取权限，或手动粘贴链接。') }
    const link = cleanWuwaLink(text, props.accountKey)
    if (!link) throw new Error('剪贴板里没有当前角色和区服的官方记录链接。请检查后重试，或手动粘贴。')
    return { url: link }
  })
}
const fromRecords = (records, kind = source.value) => ({ records, source: kind, latest_confirmed: latest.value, continuity_confirmed: continuous.value })
const fromFile = () => show('', async () => {
  if (file.value.size > MAX) throw new Error('文件最大 2 MiB。')
  try { return fromRecords(JSON.parse(await file.value.text())) } catch (failure) { throw failure instanceof SyntaxError ? new Error('文件不是有效的 JSON。') : failure }
})
function fromData(data) { clearFile(); source.value = 'json_import'; show('', () => { if (new Blob([JSON.stringify(data)]).size > MAX) throw new Error('记录超过 2 MiB，请分批导入。'); return fromRecords(data, 'json_import') }) }
async function commit() {
  if (!preview.value || busy.value) return
  const { preview_id } = preview.value
  busy.value = true; error.value = ''
  try { const answer = await request.run('gacha/import', { preview_id }); if (answer) { clear(); emit('imported', answer) } }
  catch (failure) { preview.value = null; error.value = failure.message; busy.value = false }
}
defineExpose({ paste })
</script>
<template>
  <Sheet :open="open" @update:open="close">
    <SheetContent class="gap-0 data-[side=right]:w-full data-[side=right]:sm:max-w-xl">
      <SheetHeader class="border-b px-5 py-4 pr-12"><SheetTitle class="text-xl">导入抽卡记录</SheetTitle><SheetDescription>先看预览，确认后才写入。记录保存在你的账号里，只有你能看到。</SheetDescription></SheetHeader>
      <div class="flex flex-1 flex-col gap-7 overflow-y-auto overscroll-contain px-5 py-5">
        <div v-if="busy || error || preview" ref="result" class="scroll-mt-4">
          <p v-if="busy" role="status" class="flex items-center gap-2"><Spinner />{{ preview ? '正在写入' : '正在准备预览' }}</p>
          <Notice v-if="error" tone="error">{{ error }}</Notice>
          <section v-if="preview" class="border-foreground border-y-2 py-3" aria-label="导入预览">
            <h3 class="font-semibold">预览：{{ preview.kind || KINDS[preview.import_kind] || '抽卡记录' }}</h3>
            <dl class="mt-2 flex flex-wrap gap-x-8 gap-y-2"><div v-for="[label, number] in [['收到', preview.received], ['新增', preview.new_records], ['重复', preview.duplicates]]" :key="label"><dt class="text-muted-foreground text-[13px]">{{ label }}</dt><dd><b class="text-2xl font-semibold">{{ value(number) }}</b> 条</dd></div></dl>
            <p class="mt-2">还没有写入。{{ preview.message ? `${preview.message}。` : '' }}</p>
            <p v-if="list(preview.failed_pools).length" class="text-destructive mt-1">这些卡池读取失败：{{ poolList(preview.failed_pools, poolNames()) }}。确认后只写入成功的部分。</p>
            <p v-if="list(preview.diagnostics).length" class="text-muted-foreground mt-1 text-[13px]">{{ preview.diagnostics.map(gachaReason).join('；') }}。</p>
            <div class="mt-3 flex flex-wrap gap-2"><Button :disabled="busy" @click="commit">确认导入</Button><Button variant="outline" :disabled="busy" @click="invalidate">放弃这次预览</Button></div>
          </section>
        </div>

        <section><h3 class="font-semibold">官方记录链接</h3>
          <form class="mt-2 flex flex-wrap items-end gap-2" @submit.prevent="fromLink"><Field class="min-w-48 flex-1"><FieldLabel for="gacha-link">授权链接</FieldLabel><Input id="gacha-link" type="password" autocomplete="off" spellcheck="false" placeholder="粘贴游戏里的唤取记录链接" :disabled="busy" :model-value="url" @update:model-value="text => { url = String(text ?? ''); if (preview) invalidate() }" /></Field><Button type="submit" :disabled="busy || !url.trim()">预览链接</Button><Button type="button" variant="outline" :disabled="busy" @click="paste">从剪贴板读取</Button></form>
          <p class="text-muted-foreground mt-2 text-[13px]">链接里有临时授权，只用于这一次，用完立即清空，不会保存。</p>
        </section>

        <section><h3 class="font-semibold">文件</h3>
          <LinkedFile class="mt-2" game="wuwa" :account="accountKey" :busy="busy" @clear="clearFile" @preview="fromData" />
          <div class="mt-3 grid items-end gap-3 sm:grid-cols-[12rem_minmax(0,1fr)_auto]">
            <Field><FieldLabel for="gacha-source">文件来源</FieldLabel><Select v-model="source" :disabled="busy" @update:model-value="invalidate"><SelectTrigger id="gacha-source" class="w-full"><SelectValue /></SelectTrigger><SelectContent><SelectGroup><SelectItem v-for="[id, label] in SOURCES" :key="id" :value="id">{{ label }}</SelectItem></SelectGroup></SelectContent></Select></Field>
            <Field><FieldLabel for="gacha-file">JSON 文件</FieldLabel><input id="gacha-file" ref="picker" type="file" accept=".json,application/json" :disabled="busy" class="border-input file:bg-muted file:text-foreground focus-visible:ring-ring/50 h-8 w-full min-w-0 rounded-lg border text-sm outline-none file:mr-3 file:h-full file:border-0 file:px-3 focus-visible:ring-3 pointer-coarse:h-11" @change="event => { const [picked] = event.target.files || []; invalidate(); latest = continuous = false; file = picked || null }" /></Field>
            <Button variant="outline" :disabled="busy || !file" @click="fromFile">预览文件</Button>
          </div>
          <template v-if="source === 'json_import'"><label class="mt-3 flex items-center gap-2"><Checkbox v-model="latest" :disabled="busy" @update:model-value="invalidate" />文件包含最新的抽卡记录</label><label class="mt-2 flex items-center gap-2"><Checkbox v-model="continuous" :disabled="busy" @update:model-value="invalidate" />记录连续，没有遗漏</label></template>
          <FieldDescription class="mt-2">单个文件最大 2 MiB。{{ source === 'json_import' ? '两项都确认后，才能推算垫抽。' : '这种文件只有五星汇总，没有逐抽明细，不计入抽数。' }}</FieldDescription>
        </section>

        <section><div class="flex flex-wrap items-center justify-between gap-2"><h3 class="font-semibold">截图或录屏</h3><Button size="sm" variant="outline" :disabled="busy" :aria-expanded="reading" @click="togglePictures">{{ reading ? '收起' : '从截图或录屏识别' }}</Button></div>
          <ScreenshotImport v-if="reading" class="mt-3" :account-key="accountKey" :busy="busy" @clear="clearFile" @draft="value => draft = value" @preview="fromData" />
          <p v-else class="text-muted-foreground mt-1 text-[13px]">图片只在这台设备上识别，不会上传。</p>
        </section>
      </div>
    </SheetContent>
  </Sheet>
</template>
