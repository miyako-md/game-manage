<script setup>
import { computed, onBeforeUnmount, onMounted, reactive, ref } from 'vue'
import { CopyIcon, DownloadIcon, PencilIcon, PlusIcon, Trash2Icon } from '@lucide/vue'
import { toast } from 'vue-sonner'
import { deleteBlueprint, exportBlueprints, getBlueprints, saveBlueprint, updateBlueprint } from '../../../endfield-tools-api.js'
import { Button } from '@/components/ui/button'
import { Field, FieldLabel } from '@/components/ui/field'
import { Input } from '@/components/ui/input'
import { Sheet, SheetContent, SheetDescription, SheetFooter, SheetHeader, SheetTitle } from '@/components/ui/sheet'
import { Spinner } from '@/components/ui/spinner'
import { Textarea } from '@/components/ui/textarea'
import Block from '@/components/Block.vue'
import Notice from '@/components/Notice.vue'
import { confirm } from '@/app/confirm.js'
import MissingSource from './MissingSource.vue'
import SourceNote from './SourceNote.vue'
import { rows, timeOf } from './profile.js'
import { saveJson, useRequest } from './requests.js'
import { useSources } from './sources.js'

/** The reader's own notebook of share codes, kept per Skland character. Codes are never sent to the game. */
const { skland, workspace } = useSources()
const { data, busy, error, load } = useRequest(signal => getBlueprints(signal)), items = computed(() => rows(data.value?.items))
onMounted(() => { if (skland.value) load() })
const EMPTY = { name: '', code: '', notes: '' }, textOf = item => ({ name: item.name || '', code: item.code || '', notes: item.notes || '' })
const editing = ref(false), id = ref(null), form = reactive({ ...EMPTY }), working = ref(false), problem = ref('')
let original = EMPTY, gone = false
const dirty = computed(() => editing.value && Object.keys(EMPTY).some(key => form[key] !== original[key]))
onBeforeUnmount(workspace.guard(() => dirty.value))
onBeforeUnmount(() => { gone = true })
function edit(item) { id.value = item?.id ?? null; original = item ? textOf(item) : EMPTY; Object.assign(form, original); problem.value = ''; editing.value = true }
async function close(next) {
  if (next) return
  if (working.value || (dirty.value && !await confirm({ title: '放弃未保存的修改？', text: '刚才填写的内容不会保留。', action: '放弃修改' }))) return
  editing.value = false
}
/** Runs one change and reads the list again. A change without a readable answer is never reported as done. */
async function change(run, done) {
  if (working.value) return ''
  working.value = true
  try { await run(); if (!gone) { toast.success(done); load() } return '' }
  catch (failure) { return failure.name === 'AbortError' ? '' : failure.message } finally { working.value = false }
}
async function save() {
  const item = { name: form.name.trim(), code: form.code.trim(), notes: form.notes.trim() }
  if (!item.name || !item.code) { problem.value = '请填写名称和分享码。'; return }
  problem.value = ''
  let saved = false
  problem.value = await change(async () => { await (id.value == null ? saveBlueprint(item) : updateBlueprint(id.value, item)); saved = true }, '蓝图已保存')
  if (saved) editing.value = false
}
async function remove(item) {
  if (!await confirm({ title: `删除蓝图“${item.name}”？`, text: '只删除这里的收藏，不影响游戏。删除后不能恢复。', action: '删除' }) || gone) return
  const failure = await change(() => deleteBlueprint(item.id), '蓝图已删除')
  if (failure) toast.error('没有删除成功', { description: failure })
}
async function copy(item) {
  try { await navigator.clipboard.writeText(item.code); toast.success('分享码已复制') } catch { toast.error('复制失败，请手动选取分享码。') }
}
const exporting = ref(false)
async function download() {
  if (exporting.value) return
  exporting.value = true
  try { const answer = await exportBlueprints(); if (!gone) saveJson('endfield-blueprints.json', answer, 2) }
  catch (failure) { if (!gone && failure.name !== 'AbortError') toast.error(failure.message) } finally { exporting.value = false }
}
</script>
<template>
  <div class="flex flex-col gap-8">
    <SourceNote :uses="['skland']" />
    <MissingSource v-if="!skland" need="skland" shows="你收藏的蓝图分享码" />
    <Block v-else title="蓝图收藏" :note="data ? `${items.length} 个` : ''">
      <template #actions><div class="flex flex-wrap gap-2"><Button size="sm" variant="outline" :disabled="exporting" @click="download"><DownloadIcon data-icon="inline-start" />导出备份</Button><Button size="sm" @click="edit(null)"><PlusIcon data-icon="inline-start" />添加蓝图</Button></div></template>
      <Notice v-if="error" class="mb-3" :title="data ? '列表没有更新，显示上次的内容' : '蓝图读取失败'">{{ error }}<template #action><Button size="sm" variant="outline" :disabled="busy" @click="load()">重新读取</Button></template></Notice>
      <p v-if="!data && busy" role="status" class="text-muted-foreground flex items-center gap-2 py-4"><Spinner />正在读取蓝图</p>
      <p v-else-if="data && !items.length" class="text-muted-foreground border-b py-4">还没有收藏蓝图。添加后可以随时复制分享码。</p>
      <ul v-else><li v-for="item in items" :key="item.id" class="grid items-center gap-x-6 gap-y-1.5 border-b py-3 md:grid-cols-[minmax(0,1fr)_minmax(0,1.4fr)_auto]">
        <div class="min-w-0"><h3 class="font-medium [overflow-wrap:anywhere]">{{ item.name }}</h3><p v-if="item.updated_at" class="text-muted-foreground text-[13px]">修改于 {{ timeOf(item.updated_at) }}</p></div>
        <div class="min-w-0"><code class="line-clamp-2 font-mono text-[13px] [overflow-wrap:anywhere] select-all">{{ item.code }}</code><p v-if="item.notes" class="text-muted-foreground mt-0.5 text-[13px] whitespace-pre-line [overflow-wrap:anywhere]">{{ item.notes }}</p></div>
        <div class="flex gap-1"><Button size="sm" variant="outline" :aria-label="`复制“${item.name}”的分享码`" @click="copy(item)"><CopyIcon data-icon="inline-start" />复制</Button><Button size="icon-sm" variant="ghost" class="pointer-coarse:size-11" :disabled="working" :aria-label="`编辑“${item.name}”`" @click="edit(item)"><PencilIcon /></Button><Button size="icon-sm" variant="ghost" class="pointer-coarse:size-11" :disabled="working" :aria-label="`删除“${item.name}”`" @click="remove(item)"><Trash2Icon /></Button></div>
      </li></ul>
      <p class="text-muted-foreground mt-3 text-[13px]">分享码由你自己填写，保存在这个角色名下，不会提交到游戏。</p>
    </Block>
    <Sheet :open="editing" @update:open="close"><SheetContent class="gap-0 data-[side=right]:w-full data-[side=right]:sm:max-w-md">
      <SheetHeader class="border-b px-5 py-4 pr-12"><SheetTitle class="text-xl">{{ id == null ? '添加蓝图' : '编辑蓝图' }}</SheetTitle><SheetDescription>名称和分享码必须填写。</SheetDescription></SheetHeader>
      <form id="blueprint-form" class="flex flex-1 flex-col gap-4 overflow-y-auto px-5 py-5" @submit.prevent="save"><Field><FieldLabel for="blueprint-name">名称</FieldLabel><Input id="blueprint-name" v-model="form.name" maxlength="100" required :disabled="working" /></Field><Field><FieldLabel for="blueprint-code">分享码</FieldLabel><Textarea id="blueprint-code" v-model="form.code" maxlength="2000" rows="3" required class="font-mono" :disabled="working" /></Field><Field><FieldLabel for="blueprint-notes">备注</FieldLabel><Textarea id="blueprint-notes" v-model="form.notes" maxlength="2000" rows="4" :disabled="working" /></Field></form>
      <SheetFooter class="flex-row flex-wrap items-center border-t px-5 py-4"><p class="min-w-40 flex-1 text-[13px]" :class="problem && 'text-destructive'" :role="problem ? 'alert' : 'status'">{{ problem }}</p><Button variant="outline" :disabled="working" @click="close(false)">取消</Button><Button type="submit" form="blueprint-form" :disabled="working || !dirty">{{ working ? '正在保存' : '保存' }}</Button></SheetFooter>
    </SheetContent></Sheet>
  </div>
</template>
