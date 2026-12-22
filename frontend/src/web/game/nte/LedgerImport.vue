<script setup>
import { computed, onBeforeUnmount, ref, watch } from 'vue'
import { FileUpIcon } from '@lucide/vue'
import { importLedger, poolLabel, previewLedger, requirementLabel } from '../../../nte-gacha-api.js'
import { Button } from '@/components/ui/button'
import { Checkbox } from '@/components/ui/checkbox'
import { Sheet, SheetContent, SheetDescription, SheetHeader, SheetTitle } from '@/components/ui/sheet'
import { Tabs, TabsList, TabsTrigger } from '@/components/ui/tabs'
import Notice from '@/components/Notice.vue'
import OutLink from '@/components/OutLink.vue'
import { confirm } from '@/app/confirm.js'
import LinkedFile from '@/tools/LinkedFile.vue'
import { useGame } from '../use-game.js'
import ScreenshotImport from './ScreenshotImport.vue'

/**
 * Brings records into the ledger: a file, a remembered file, or pictures read in the browser. Nothing is
 * written before the reader has seen the server's preview and confirmed it. Changing the file or one of
 * the statements about it makes the preview void.
 */
const open = defineModel('open', { type: Boolean })
const emit = defineEmits(['done'])
const { scope, workspace } = useGame()
onBeforeUnmount(workspace.guard(() => draft.value))
// The same name the current site gives a remembered file.
const account = computed(() => scope.value.account_id && scope.value.role_id ? `${scope.value.account_id}:${scope.value.role_id}` : '')
const MAX = 8 * 1024 * 1024
const mode = ref('file'), input = ref(null), content = ref(null), fileName = ref(''), preview = ref(null), busy = ref(false), saving = ref(false), error = ref(''), draft = ref(false)
const latest = ref(false), continuous = ref(false), identity = ref(false)
let ticket = 0
onBeforeUnmount(() => { ticket++ })
function clear() {
  ticket++; busy.value = false
  if (input.value) input.value.value = ''
  content.value = preview.value = null; fileName.value = error.value = ''
  latest.value = continuous.value = identity.value = false
}
watch([latest, continuous, identity], () => { preview.value = null }, { flush: 'sync' })
watch(open, shown => { if (shown) { clear(); mode.value = 'file'; draft.value = false } })
async function mayLeave() {
  if (draft.value && !await confirm({ title: '放弃识别的记录？', text: '已经识别和核对的截图记录不会保留。', action: '放弃' })) return false
  draft.value = false
  return true
}
async function turn(next) { if (next !== mode.value && await mayLeave()) { clear(); mode.value = next } }
async function close(next) { if (next) open.value = true; else if (!saving.value && await mayLeave()) open.value = false }

async function choose(event) {
  const file = event.target.files?.[0]
  clear()
  if (!file) return
  const mine = ++ticket
  fileName.value = file.name
  if (file.size > MAX) { error.value = '文件超过 8 MB，请分批导入。'; return }
  try { const value = JSON.parse(await file.text()); if (mine === ticket) content.value = value }
  catch { if (mine === ticket) error.value = '这个文件不是有效的 JSON。请导出原始记录后再试。' }
}
const body = () => ({ document: content.value, latest_confirmed: latest.value, continuity_confirmed: continuous.value, identity_confirmed: identity.value })
async function inspect() {
  if (!content.value || busy.value) return
  const mine = ++ticket
  busy.value = true; error.value = ''; preview.value = null
  try { const answer = await previewLedger(body()); if (mine === ticket) preview.value = answer }
  catch (failure) { if (mine === ticket && failure.name !== 'AbortError') error.value = failure.message }
  finally { if (mine === ticket) busy.value = false }
}
function take(data, name) { clear(); content.value = data; fileName.value = name; identity.value = name === ''; inspect() }
async function commit() {
  if (!preview.value || busy.value) return
  const mine = ++ticket
  busy.value = saving.value = true; error.value = ''
  try { const answer = await importLedger({ ...body(), preview_id: preview.value.preview_id }); if (mine === ticket) { draft.value = false; emit('done', answer) } }
  catch (failure) {
    // Without an answer the records may have arrived; the server ignores those it already has.
    if (mine === ticket && failure.name !== 'AbortError') error.value = failure instanceof TypeError ? '没有确认导入结果。请刷新账本核对后再决定是否重试，重复的记录不会再写一次。' : failure.message
  }
  finally { saving.value = false; if (mine === ticket) busy.value = false }
}
const notes = computed(() => [...(preview.value?.warnings || []), ...(preview.value?.missing_requirements || [])].map(requirementLabel))
const blocked = computed(() => preview.value?.identity_confirmation_required && !identity.value)
const STATEMENTS = [[latest, '文件包含导出时这个卡池的最新一抽'], [continuous, '记录是连续的，没有漏页或缺行'], [identity, '文件没有写明角色时，我确认它属于当前角色']]
</script>
<template>
  <Sheet :open="open" @update:open="close">
    <SheetContent class="gap-0 data-[side=right]:w-full data-[side=right]:sm:max-w-3xl">
      <SheetHeader class="border-b px-5 py-4 pr-12"><SheetTitle class="text-xl">导入逐抽记录</SheetTitle><SheetDescription>先校验并预览，确认后才写入当前角色的账本。</SheetDescription></SheetHeader>
      <div class="line-nte flex flex-1 flex-col gap-5 overflow-y-auto overscroll-contain px-5 py-5">
        <Tabs :model-value="mode" @update:model-value="turn"><TabsList aria-label="导入方式"><TabsTrigger value="file" class="px-3" :disabled="busy">JSON 文件</TabsTrigger><TabsTrigger value="pictures" class="px-3" :disabled="busy">截图或录屏</TabsTrigger></TabsList></Tabs>
        <ScreenshotImport v-if="mode === 'pictures'" :busy="busy" @clear="clear" @draft="value => draft = value" @preview="data => take(data, '')" />
        <template v-else>
          <LinkedFile game="nte" :account="account" :busy="busy" @clear="clear" @preview="data => take(data, '已读取关联的文件')" />
          <div class="flex flex-wrap items-center gap-3"><Button as="label" variant="outline" class="has-focus-visible:ring-ring/50 cursor-pointer has-focus-visible:ring-3" :class="busy && 'pointer-events-none opacity-50'"><FileUpIcon data-icon="inline-start" />选择 JSON 文件<input ref="input" type="file" accept=".json,application/json" class="sr-only" :disabled="busy" @change="choose" /></Button><span v-if="fileName" class="[overflow-wrap:anywhere]">{{ fileName }}</span><span v-else class="text-muted-foreground text-[13px]">最多 8 MB、50,000 条</span></div>
          <fieldset :disabled="busy" class="flex flex-col gap-1"><legend class="pb-1 font-medium">请如实勾选，只有连续完整的记录才能算出垫抽</legend><label v-for="[flag, text] in STATEMENTS" :key="text" class="flex min-h-9 items-center gap-2.5"><Checkbox :model-value="flag.value" @update:model-value="value => flag.value = value" />{{ text }}</label></fieldset>
          <Button class="self-start" variant="outline" :disabled="busy || !content" @click="inspect">{{ busy && !preview ? '正在校验' : '校验并预览' }}</Button>
          <details class="border-t pt-3"><summary class="cursor-pointer font-medium">可以导入哪些文件</summary><p class="text-muted-foreground mt-2 max-w-prose">逐抽历史导出文件（nte-history-export 第 1 版），或从这个账本导出的备份。社区的出 S 汇总不能导入。文件有缺页或读取错误时，要补全记录才能计算垫抽。</p><p class="mt-1"><OutLink href="https://github.com/Golumpa/nte-exporter">nte-exporter 的文件格式说明</OutLink></p></details>
        </template>
        <Notice v-if="error" tone="error">{{ error }}</Notice>
        <section v-if="preview" class="border-foreground border-t-2 pt-3" role="status" aria-label="导入预览">
          <h3 class="font-semibold">预览</h3>
          <dl class="mt-2 flex flex-wrap gap-x-8 gap-y-2"><div v-for="[label, value] in [['文件里', preview.record_count], ['新增', preview.new_records], ['重复', preview.duplicates]]" :key="label"><dt class="text-muted-foreground text-[13px]">{{ label }}</dt><dd><b class="text-2xl font-semibold">{{ value ?? '未知' }}</b> 条</dd></div></dl>
          <p v-if="preview.pools?.length" class="mt-2">卡池：{{ preview.pools.map(poolLabel).join('、') }}</p>
          <p v-if="preview.imported_rules?.length" class="mt-1">同时恢复文件里的 {{ preview.imported_rules.length }} 条卡池规则。</p>
          <ul v-if="notes.length" class="text-muted-foreground mt-2 list-disc pl-5"><li v-for="note in notes" :key="note">{{ note }}</li></ul>
          <p v-if="blocked" class="text-destructive mt-2">文件没有写明角色。请勾选“我确认它属于当前角色”，再预览一次。</p>
          <Button class="mt-3" :disabled="busy || blocked" @click="commit">{{ saving ? '正在导入' : '确认导入到当前角色' }}</Button>
        </section>
      </div>
    </SheetContent>
  </Sheet>
</template>
