<script setup>
import { computed, onMounted, onScopeDispose, ref, watch } from 'vue'
import { ArrowRightIcon, FileUpIcon, ImageUpIcon } from '@lucide/vue'
import { sectionsFor } from '../../search-index.js'
import { findTab } from './tabs.js'
import { useDrawArchive } from '../../use-draw-archive.js'
import { readView, saveView } from '../../workspace-view.js'
import { confirm } from '@/app/confirm.js'
import { useWorkspace } from '@/app/workspace.js'
import { Button } from '@/components/ui/button'
import { Spinner } from '@/components/ui/spinner'
import LineBadge from '@/components/LineBadge.vue'
import Notice from '@/components/Notice.vue'
import GameHeader from './GameHeader.vue'
import ArchiveConnection from './ArchiveConnection.vue'
import ArchiveGuide from './ArchiveGuide.vue'
import ArchiveImport from './ArchiveImport.vue'
import ArchivePlan from './ArchivePlan.vue'
import ArchiveRecords from './ArchiveRecords.vue'
import ArchiveSelect from './ArchiveSelect.vue'
import ArchiveStats from './ArchiveStats.vue'

const { route, user, replaceQuery, guard, archiveRevision } = useWorkspace()
const game = route.value.game, owner = user.value
const requested = () => route.value.game === game ? route.value.query.get('tab') : null
const initial = requested() || readView(owner, game)
function navigate(tab) {
  if (route.value.game !== game || owner !== user.value) return
  saveView(owner, game, tab)
  if (requested() !== tab) replaceQuery({ tab })
}
const vm = useDrawArchive(game, { owner, initial, navigate })
const high = vm.ak ? '六星' : '五星'
const tabs = sectionsFor({ game_id: game }).map(([id, label]) => ({ id, label }))
const errorNotice = ref(null), pickerRevision = ref(0), connection = ref(null)
watch(requested, tab => {
  if (route.value.game !== game) return
  const next = findTab(game, tabs, tab) || 'gacha'
  if (next !== vm.tab) vm.select(next)
  else if (tab !== next) navigate(next)
})
watch(() => vm.error, message => {
  if (!message) return
  const top = errorNotice.value?.$el.getBoundingClientRect().top
  if (top < 56) scrollBy({ top: top - 68, behavior: 'instant' })
}, { flush: 'post' })
const dirty = computed(() => vm.planEdited || !!vm.manual.trim())
// Tabs of this game share one page and keep its drafts. Anything else, or closing the browser tab, loses them.
onScopeDispose(guard(next => dirty.value && (next?.page !== 'game' || next.game !== game)))
async function choose(uid) {
  if (!(dirty.value || vm.preview) || await confirm({ title: '切换游戏 UID？', text: '尚未保存的规划、补录内容和导入预览会被清空。', action: '切换 UID' }))
    await vm.choose(uid)
  // A native picker has already moved, even if the user cancels or the request fails.
  if (vm.profile?.uid !== uid) pickerRevision.value++
}
function refresh() {
  // Same contract as the rest of the site. Only the explicit game buttons
  // may contact the publisher, import rows or switch to the connected UID.
  if (!vm.demo && !vm.busy && !vm.passport.state.open) vm.reload()
}
if (archiveRevision) watch(archiveRevision, refresh)
onMounted(() => { navigate(vm.tab); vm.reload() })
</script>
<template>
  <div :class="'line-' + game">
    <GameHeader :game="game" :tabs="tabs" :current="vm.tab" :select="vm.select">
      <div>
        <p class="mb-2 flex w-fit items-center gap-2 text-sm font-semibold tracking-[0.12em] text-white/85 max-[374px]:text-[11px] max-[374px]:tracking-normal"><LineBadge :game="game" />{{ vm.meta.english }}</p>
        <h1 class="title text-[clamp(1.85rem,4vw,3.15rem)] leading-tight [text-shadow:0_2px_14px_rgb(0_0_0/0.45)]">{{ vm.meta.title }}</h1>
      </div>
      <template v-if="vm.profile">
        <dl class="flex flex-wrap gap-x-7 gap-y-1 md:gap-x-10">
          <div v-for="[name, value] in [['累计' + vm.meta.action, vm.stats.total], [high + '总数', vm.stats.high], ['卡池', vm.stats.pools.length]]" :key="name">
            <dt class="text-[13px] text-white/80">{{ name }}</dt><dd class="num text-4xl leading-tight">{{ value.toLocaleString() }}</dd>
          </div>
        </dl>
        <div v-if="vm.demo" class="flex items-center gap-3">
          <span class="text-sm font-medium text-white">演示数据 · 只读</span>
          <Button size="sm" variant="outline" class="border-white/30 bg-black/35 text-white hover:bg-black/55 hover:text-white" @click="vm.reload">退出演示</Button>
        </div>
        <div v-else class="flex w-full flex-wrap items-center gap-3">
          <ArchiveSelect v-if="vm.profiles.length > 1" :key="pickerRevision" :model-value="vm.profile.uid" hero label="切换 UID" :disabled="!!vm.busy" class="max-w-full" @update:model-value="choose">
            <option v-for="p in vm.profiles" :key="p.uid" :value="p.uid">UID {{ p.uid }}</option>
          </ArchiveSelect>
          <span v-else class="text-sm text-white/85">UID {{ vm.profile.uid }}</span>
          <Button v-if="vm.tab !== 'import'" variant="outline" size="sm" class="border-white/30 bg-black/35 text-white hover:bg-black/55 hover:text-white" @click="vm.select('import')"><FileUpIcon data-icon="inline-start" />导入记录</Button>
        </div>
      </template>
      <template v-else-if="!vm.busy">
        <p class="max-w-sm text-[15px] text-white/90 max-md:max-w-[65%]">{{ vm.ak ? '同步寻访记录，按卡池查看六星间隔和攒抽进度。' : '查看官方五星统计，整理跃迁明细和攒抽计划。' }}</p>
        <div class="flex flex-wrap gap-2.5">
          <Button v-if="vm.tab === 'gacha'" class="bg-(--line) text-(--line-on) hover:bg-(--line)/85" @click="connection?.activate()">
            {{ !vm.ak ? '查看官方统计' : vm.passport.state.saved && !vm.passport.state.stale ? '同步寻访' : '连接鹰角账号' }}
          </Button>
          <Button v-else-if="vm.tab !== 'import'" class="bg-(--line) text-(--line-on) hover:bg-(--line)/85" @click="vm.select('import')"><FileUpIcon data-icon="inline-start" />导入记录</Button>
          <Button v-if="!vm.hasDraft" variant="outline" class="border-white/30 bg-black/35 text-white hover:bg-black/55 hover:text-white" @click="vm.showDemo">查看演示<ArrowRightIcon data-icon="inline-end" /></Button>
        </div>
      </template>
      <p v-else class="flex items-center gap-2"><Spinner />{{ vm.busy }}</p>
    </GameHeader>
    <div class="wrap flex min-w-0 flex-col gap-5 pt-5 md:gap-6 md:pt-7">
      <Notice v-if="vm.error" ref="errorNotice" tone="error" :title="vm.error">
        <template v-if="!vm.profile && !vm.busy && !vm.hasDraft && !vm.passport.state.open && vm.tab !== 'import'" #action><Button variant="outline" size="sm" @click="vm.reload">重试</Button></template>
      </Notice>
      <Notice v-if="vm.note" :title="vm.note" />
      <div v-if="vm.busy" role="status" class="text-muted-foreground flex items-center gap-2 text-sm">
        <Spinner />{{ vm.busy }}<Button v-if="vm.busy.includes('识别') || vm.busy.includes('逐池')" size="sm" variant="ghost" @click="vm.cancel">取消</Button>
      </div>
      <ArchiveConnection v-if="!vm.demo && (vm.tab==='gacha' || vm.tab==='import')" ref="connection" :vm="vm" />
      <template v-if="vm.tab === 'import'">
        <Notice v-if="vm.demo" title="演示档案仅供查看">请先退出演示，再导入或管理自己的记录。</Notice>
        <ArchiveImport v-else :vm="vm" />
      </template>
      <ArchivePlan v-else-if="vm.tab === 'plan'" :vm="vm" />
      <ArchiveRecords v-else-if="vm.profile && vm.tab === 'records'" :vm="vm" />
      <ArchiveStats v-else-if="vm.profile && vm.pool" :vm="vm" />
      <div v-else-if="!vm.busy" class="grid gap-5 lg:grid-cols-2">
        <ArchiveGuide :ak="vm.ak">
          <Button size="sm" class="bg-(--line) text-(--line-on) hover:bg-(--line)/85" @click="vm.select('import')"><FileUpIcon data-icon="inline-start" />导入记录</Button>
        </ArchiveGuide>
        <section class="panel flex min-w-0 flex-col items-start gap-3 p-5 md:p-6">
          <h2 class="title section-title text-xl">从截图开始</h2>
          <p class="text-muted-foreground text-sm leading-relaxed">截取同一卡池的历史列表，保留完整时间和名称。截图留在浏览器内，核对星级和顺序后再导入。</p>
          <Button size="sm" variant="outline" @click="vm.mode = 'manual'; vm.select('import')"><ImageUpIcon data-icon="inline-start" />截图与补录</Button>
        </section>
      </div>
    </div>
  </div>
</template>
