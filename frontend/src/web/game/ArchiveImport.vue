<script setup>
import { ref, watch } from 'vue'
import { DownloadIcon, FileUpIcon, LinkIcon, RefreshCwIcon } from '@lucide/vue'
import { confirm } from '@/app/confirm.js'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import ArchiveGuide from './ArchiveGuide.vue'
import ArchiveManual from './ArchiveManual.vue'
import ArchiveSelect from './ArchiveSelect.vue'

const { vm } = defineProps({ vm: { type: Object, required: true } })
const picker = ref(null), over = ref(false), previewPane = ref(null), fileChoices = ref(null)
watch(() => vm.choices, choices => {
  const panel = fileChoices.value
  if (choices?.length > 1 && panel && panel.getBoundingClientRect().bottom > innerHeight - 80)
    panel.scrollIntoView({ block: 'center', behavior: 'instant' })
}, { flush: 'post' })
watch(() => vm.preview, preview => {
  if (preview && previewPane.value && previewPane.value.getBoundingClientRect().bottom > innerHeight - 80)
    previewPane.value.scrollIntoView({ block: 'center', behavior: 'instant' })
}, { flush: 'post' })
function clearInput() {
  vm.resetInput()
  vm.uid = vm.profile?.uid || ''
  vm.zone = vm.profile?.timezone ?? 8
}
async function switchMode(next) {
  if (vm.busy || next === vm.mode) return
  if (vm.manual.trim() && !await confirm({
    title: '切换到记录文件？', text: '本次补录的文字和预览会被清空。', action: '清空并切换',
  })) return
  clearInput()
  vm.mode = next
}
async function applyPreview() {
  const preview = vm.preview
  if (!preview || vm.busy || vm.demo) return
  const uid = preview.doc.uid
  const switching = vm.profile && vm.profile.uid !== uid
  if (vm.planEdited && switching && !await confirm({
    title: '导入到 UID ' + uid + '？', text: '导入后将切换到这个 UID，当前未保存的规划会被清空。', action: '导入并切换',
  })) return
  if (preview !== vm.preview) return
  await vm.confirmImport()
}
function pick(event) {
  const file = event.target.files?.[0]
  event.target.value = ''
  if (file) vm.openFile(file)
}
function drop(event) {
  over.value = false
  if (!vm.busy) vm.openFile(event.dataTransfer.files[0])
}
async function remove() {
  if (!vm.profile || vm.busy || vm.demo) return
  const { uid, revision } = vm.profile
  const agreed = await confirm({
    title: '删除 UID ' + uid + ' 的档案？',
    text: '将删除这个 UID 的全部' + vm.meta.action + '记录和攒抽规划，已连接的授权会保留。此操作无法撤销，建议先导出通用备份。',
    action: '确认删除',
  })
  if (agreed && vm.profile?.uid === uid && vm.profile.revision === revision) await vm.remove()
}
</script>
<template>
  <div class="grid min-w-0 items-start gap-5 lg:grid-cols-[minmax(0,1.45fr)_minmax(19rem,1fr)]">
    <section class="panel min-w-0 p-4 md:p-6">
      <div class="mb-5 flex flex-wrap items-center justify-between gap-3">
        <h2 class="title section-title text-xl">导入{{ vm.meta.action }}记录</h2>
        <div class="seg" role="group" aria-label="导入方式">
          <button v-for="(name, key) in {file:'记录文件',manual:'截图与补录'}" :key="key" class="seg-item max-md:min-h-10"
            :data-state="vm.mode === key ? 'on' : 'off'" :aria-pressed="vm.mode === key" :disabled="!!vm.busy" @click="switchMode(key)">{{ name }}</button>
        </div>
      </div>
      <fieldset :disabled="!!vm.busy" class="min-w-0">
        <div v-if="vm.mode === 'file'" class="grid min-w-0 gap-4">
          <div class="flex min-w-0 flex-col items-center gap-2 rounded-lg border border-dashed px-4 py-7 text-center transition-colors"
            :class="over ? 'border-(--line) bg-(--line)/10' : 'border-input bg-muted/45'"
            @dragover.prevent="over = true" @dragleave="over = false" @drop.prevent="drop">
            <FileUpIcon class="mb-1 size-7 text-(--line-text)" aria-hidden="true" />
            <p class="max-w-full font-semibold [overflow-wrap:anywhere]">{{ vm.filename || '选择或拖入逐抽文件' }}</p>
            <p class="text-muted-foreground text-sm">{{ vm.meta.formats }}，以及管家通用备份。最多 8 MiB。</p>
            <input ref="picker" type="file" accept=".json,application/json" hidden aria-label="选择逐抽文件" @change="pick" />
            <div class="mt-2 flex flex-wrap justify-center gap-2">
              <Button class="bg-(--line) text-(--line-on) hover:bg-(--line)/85" @click="picker.click()">{{ vm.filename ? '更换 JSON 文件' : '选择 JSON 文件' }}</Button>
              <Button v-if="vm.filename" variant="ghost" @click="clearInput">移除文件</Button>
            </div>
          </div>
          <div v-if="vm.canLink" class="grid gap-2">
            <div class="flex flex-wrap gap-2">
              <Button v-if="vm.handle" variant="outline" size="sm" @click="vm.associate('read')"><RefreshCwIcon data-icon="inline-start" />从关联文件更新</Button>
              <Button size="sm" variant="outline" @click="vm.associate('pick')"><LinkIcon data-icon="inline-start" />{{ vm.handle ? '更换关联文件' : '关联记录文件' }}</Button>
              <Button v-if="vm.handle" size="sm" variant="ghost" @click="vm.associate('forget')">解除关联</Button>
            </div>
            <p class="text-muted-foreground text-[13px] leading-relaxed">浏览器只记住你选择的文件。原工具更新文件后，点击更新并确认导入。</p>
          </div>
          <div v-if="vm.filename" ref="fileChoices" class="grid min-w-0 gap-3 border-t pt-4 text-sm">
            <label v-if="vm.choices.length > 1" class="grid gap-1.5 font-medium">选择要导入的游戏 UID
              <ArchiveSelect v-model="vm.uid" label="导入 UID">
                <option value="" disabled>请选择 UID</option>
                <option v-for="uid in vm.choices" :key="uid" :value="uid">UID {{ uid }}</option>
              </ArchiveSelect>
            </label>
            <label v-else-if="!vm.choices.length && vm.ak" class="grid gap-1.5 font-medium">文件未提供 UID，请填写本人游戏 UID
              <Input v-model="vm.uid" inputmode="numeric" maxlength="20" aria-label="导入 UID" autocomplete="off" placeholder="请核对游戏内 UID" />
            </label>
            <p v-else class="font-medium">文件 UID {{ vm.uid }}</p>
            <label v-if="vm.ak" class="grid gap-1.5 font-medium">缺少寻访分类时
              <ArchiveSelect v-model="vm.category" label="缺省寻访分类">
                <option value="">按各期卡池单独统计</option>
                <option value="normal">归入标准寻访</option><option value="classic">归入中坚寻访</option>
              </ArchiveSelect>
            </label>
            <Button v-if="!vm.preview" :disabled="!vm.uid.trim() || !!vm.busy" class="w-fit bg-(--line) text-(--line-on) hover:bg-(--line)/85" @click="vm.previewFile">预览记录</Button>
          </div>
        </div>
        <ArchiveManual v-else :vm="vm" />
      </fieldset>
      <p class="text-muted-foreground mt-4 text-[13px] leading-relaxed">预览只提交所选 UID 的记录，确认后才写入当前网站账号。请使用本人的逐抽数据。</p>
      <section v-if="vm.preview" ref="previewPane" aria-live="polite" class="mt-5 border-t pt-5">
        <h3 class="flex flex-wrap items-center justify-between gap-1 font-semibold">导入预览<span class="text-sm font-medium">UID {{ vm.preview.doc.uid }}</span></h3>
        <dl class="bg-muted my-4 grid grid-cols-3 rounded-lg py-3 text-center">
          <div v-for="[name, value] in [['新增',vm.preview.added],['重复',vm.preview.duplicates],['冲突',vm.preview.conflicts]]" :key="name">
            <dt class="text-muted-foreground text-sm">{{ name }}</dt>
            <dd class="num text-3xl" :class="name === '冲突' && value ? 'text-destructive' : ''">{{ value }}</dd>
          </div>
        </dl>
        <p v-if="vm.preview.added_sample?.length" class="text-muted-foreground text-sm">本次新增 · 最近 {{ vm.previewSample.length }} 抽</p>
        <ul class="mb-3 divide-y text-sm">
          <li v-for="(row, i) in vm.previewSample" :key="i" class="flex flex-wrap items-center justify-between gap-x-2 py-2">
            <span class="[overflow-wrap:anywhere]">{{ row.name }} · {{ row.rank == null ? '未知星级' : row.rank + ' 星' }}</span>
            <span class="text-muted-foreground tabular-nums">{{ row.time }}</span>
          </li>
        </ul>
        <p v-if="vm.preview.warning" class="text-muted-foreground mb-3 text-sm">{{ vm.preview.warning }}</p>
        <p v-if="vm.preview.conflicts" class="text-destructive mb-3 text-sm">记录存在冲突。本批不会写入，请核对 UID、卡池和来源后重试。</p>
        <p v-else-if="!vm.preview.added" class="text-muted-foreground mb-3 text-sm">没有新增记录，无需重复导入。</p>
        <p v-if="vm.conflictTimes.length" class="mb-3 text-sm">冲突时间共 {{ vm.conflictTimes.length }} 处，{{ vm.conflictTimes.slice(0,3).join('、') }}{{ vm.conflictTimes.length>3?' 等':'' }}。为避免拆开十连，可跳过这些时间的整组记录。</p>
        <Button v-if="vm.preview.added && vm.skipCount && vm.skipCount<vm.preview.doc.records.length" variant="outline" class="mb-3" :disabled="!!vm.busy" @click="vm.skipConflicts">跳过同秒 {{ vm.skipCount }} 抽并重新预览</Button>
        <div class="flex flex-wrap gap-2">
          <Button :disabled="vm.demo || !!vm.busy || !vm.preview.added || !!vm.preview.conflicts || !vm.preview.preview_id" class="bg-(--line) text-(--line-on) hover:bg-(--line)/85" @click="applyPreview">确认导入</Button>
          <Button variant="ghost" :disabled="!!vm.busy" @click="vm.preview = null">取消预览</Button>
        </div>
      </section>
    </section>
    <aside class="grid min-w-0 gap-5">
      <ArchiveGuide :ak="vm.ak" />
      <section v-if="vm.profile && !vm.demo" class="panel grid min-w-0 gap-3 p-5 md:p-6">
        <h2 class="title section-title text-xl">备份与管理</h2>
        <p class="text-muted-foreground text-sm">UID {{ vm.profile.uid }} · 共 {{ vm.stats.total }} 抽。通用备份包含已保存的规划。</p>
        <div class="flex flex-wrap gap-2">
          <Button size="sm" variant="outline" :disabled="!!vm.busy" @click="vm.download()"><DownloadIcon data-icon="inline-start" />导出通用备份</Button>
          <Button v-if="!vm.ak" size="sm" variant="outline" :disabled="!!vm.busy" @click="vm.download(true)">导出 UIGF</Button>
        </div>
        <div class="mt-1 border-t pt-4"><Button variant="destructive" size="sm" :disabled="!!vm.busy" @click="remove">删除档案</Button></div>
      </section>
    </aside>
  </div>
</template>
