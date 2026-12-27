<script setup>
import { computed, nextTick, ref, watch } from 'vue'
import { ArrowRightIcon, ExternalLinkIcon, RefreshCwIcon } from '@lucide/vue'
import { useWarpView, warpSites } from '../../use-warp-view.js'
import { useWorkspace } from '@/app/workspace.js'
import { Button } from '@/components/ui/button'
import { Spinner } from '@/components/ui/spinner'
import ArchiveSelect from './ArchiveSelect.vue'

const { vm } = defineProps({ vm: { type: Object, required: true } })
const { state, user } = useWorkspace()
const hasPassport = computed(() => state.accounts.some(row =>
  row.game === 'endfield' && row.provider === 'hypergryph' && row.state === 'active' && (!row.user_id || String(row.user_id) === user.value)))
const pass = vm.passport, auth = pass.state
const { region, site, address, generation, loading, opened, screen, scale, select, show } = useWarpView()
const confirming = ref(false), panel = ref(null)
const channel = role => role.channel === 'official' ? '官服' : 'B 服'
const primary = 'bg-(--line) text-(--line-on) hover:bg-(--line)/85'
watch(() => auth.saved, () => { confirming.value = false })

function refresh() {
  if (vm.ak && auth.saved && !auth.open && !auth.stale && !auth.unavailable) return pass.refresh()
  if (!vm.ak && opened.value) return show()
  if (!auth.open) return vm.reload()
}
async function activate() {
  if (!vm.ak) show()
  else if (!auth.open && !auth.unavailable) {
    if (auth.saved && !auth.stale) return pass.refresh()
    pass.open()
  }
  await nextTick()
  panel.value?.scrollIntoView?.({ block: 'start', behavior: 'instant' })
}
defineExpose({ activate, refresh })
</script>

<template>
  <section ref="panel" class="panel @container min-w-0 scroll-mt-18 p-4 [overflow-wrap:anywhere] md:p-5"
    :aria-label="vm.ak ? '明日方舟授权管理' : '官方跃迁统计'">
    <div class="flex flex-wrap items-center justify-between gap-4">
      <div class="min-w-0 flex-[1_1_16rem]">
        <h2 class="title section-title flex flex-wrap items-baseline gap-x-3 gap-y-1 text-xl">
          <template v-if="!vm.ak">官方跃迁统计<small class="text-muted-foreground text-sm font-normal">{{ site.title }} · {{ site.label }}</small></template>
          <template v-else-if="auth.saved">{{ auth.saved.display_name }}<small class="text-muted-foreground text-sm font-normal">{{ channel(auth.saved) }} · UID {{ auth.saved.uid }}</small></template>
          <template v-else>鹰角通行证</template>
        </h2>
        <div class="text-muted-foreground mt-1.5 text-sm leading-relaxed">
          <p v-if="!vm.ak">在官方页登录后，可在这里刷新五星和垫抽。逐抽档案单独保存。</p>
          <p v-else-if="auth.unavailable">无法读取加密授权，请联系站点管理员检查密钥。已归档记录仍可查看。</p>
          <p v-else-if="auth.stale">通行证已变更或不可用，请重新连接。</p>
          <p v-else-if="!auth.saved">首次用森空岛扫码，之后可直接刷新近 90 天的寻访记录。</p>
          <p v-else-if="vm.profile && vm.profile.uid !== auth.saved.uid">刷新将切换至授权角色，当前 UID 的档案会保留。</p>
          <p v-else>{{ auth.saved.source === 'endfield' ? '沿用本站终末地授权' : '已连接' }} · 刷新会自动去重，官网记录可能延迟约 30 分钟。</p>
        </div>
      </div>
      <div v-if="vm.ak" class="flex flex-wrap items-center gap-2 @max-lg:w-full">
        <Button v-if="auth.open" variant="outline" :disabled="!!vm.busy" @click="pass.close">取消授权</Button>
        <template v-else-if="confirming">
          <Button variant="ghost" @click="confirming = false">取消</Button>
          <Button variant="destructive" :disabled="!!vm.busy" @click="pass.forget">确认解除</Button>
        </template>
        <template v-else>
          <Button v-if="auth.saved && !auth.stale" :class="primary" :disabled="!!vm.busy || auth.unavailable" @click="pass.refresh">
            <RefreshCwIcon data-icon="inline-start" />刷新寻访记录
          </Button>
          <Button :variant="auth.saved && !auth.stale ? 'outline' : 'default'" :class="{ [primary]: !auth.saved || auth.stale }"
            :disabled="!!vm.busy || auth.unavailable" @click="pass.open">
            {{ !auth.saved ? '登录授权' : auth.stale ? '重新授权' : '切换授权' }}
          </Button>
          <Button v-if="auth.saved" variant="ghost" class="text-muted-foreground px-2" :disabled="!!vm.busy" @click="confirming = true">解除</Button>
        </template>
      </div>
      <div v-else class="flex flex-wrap items-center gap-2">
        <ArchiveSelect label="官方跃迁统计区服" :model-value="region" @update:model-value="select">
          <option v-for="(item, id) in warpSites" :key="id" :value="id">{{ item.label }}</option>
        </ArchiveSelect>
        <Button :class="primary" @click="show()">
          <RefreshCwIcon v-if="opened" data-icon="inline-start" />{{ opened ? '刷新跃迁统计' : '打开官方统计' }}
          <ArrowRightIcon v-if="!opened" data-icon="inline-end" />
        </Button>
        <Button v-if="opened" variant="ghost" class="px-2" @click="opened = false">收起</Button>
      </div>
    </div>
    <p v-if="vm.ak && confirming" role="status" class="text-muted-foreground mt-4 border-t pt-4 text-sm">解除后需要重新扫码。寻访记录、攒抽规划和终末地账号都会保留。</p>
    <div v-else-if="vm.ak && auth.open" class="mt-4 border-t pt-4">
      <div v-if="auth.stage === 'choose'" class="flex flex-col items-start gap-3">
        <h3 class="font-semibold">连接你的明日方舟角色</h3>
        <p class="text-muted-foreground max-w-2xl text-sm leading-relaxed">扫码确认后选择角色。管家会把鹰角通行证授权加密保存在当前云端服务器，供这个网站账号刷新寻访记录。只在你信任的站点上授权。</p>
        <div class="flex flex-wrap gap-2">
          <Button :class="primary" :disabled="!!vm.busy" @click="pass.begin(false)">森空岛扫码<ArrowRightIcon data-icon="inline-end" /></Button>
          <Button v-if="hasPassport" variant="outline" :disabled="!!vm.busy" @click="pass.sources">沿用本站终末地授权</Button>
        </div>
      </div>
      <div v-else-if="auth.stage === 'sources'">
        <h3 class="font-semibold">选择本站已登录的终末地通行证</h3>
        <p class="text-muted-foreground mt-1 text-sm leading-relaxed">选择后查询该通行证绑定的方舟角色。确认角色后只保存关联，原授权失效、退出或换号时需要重新连接。</p>
        <div class="mt-4 grid gap-2 @lg:grid-cols-2 @4xl:grid-cols-3">
          <Button v-for="source in auth.sources" :key="source.account_id" variant="outline" :disabled="!!vm.busy"
            class="h-auto min-w-0 justify-between gap-3 p-3 text-left whitespace-normal" @click="pass.useSource(source)">
            <span class="min-w-0">{{ source.display_name }}<small class="text-muted-foreground mt-1 block text-sm font-normal">终末地 · {{ channel(source) }} · UID {{ source.game_uid }}</small></span>
            <ArrowRightIcon />
          </Button>
        </div>
      </div>
      <div v-else-if="auth.stage === 'roles'">
        <h3 class="font-semibold">选择角色并刷新寻访记录</h3>
        <p class="text-muted-foreground mt-1 text-sm">只连接选中的 UID，原有角色的历史档案会保留。</p>
        <div class="mt-4 grid gap-2 @lg:grid-cols-2 @4xl:grid-cols-3">
          <button v-for="role in auth.roles" :key="role.channel + role.uid" type="button" :disabled="!!vm.busy"
            class="rounded-btn hover:border-(--line) focus-visible:ring-ring/50 flex min-w-0 items-center justify-between gap-2 border p-3 text-left outline-none focus-visible:ring-3 disabled:opacity-60" @click="pass.bind(role)">
            <span class="min-w-0 font-semibold">{{ role.display_name }}<small class="text-muted-foreground mt-1 block text-sm font-normal">{{ channel(role) }} · UID {{ role.uid }}</small></span>
            <ArrowRightIcon class="size-4 shrink-0 text-(--line-text)" />
          </button>
        </div>
      </div>
      <div v-else-if="auth.qr" class="flex flex-col items-center gap-4 text-center @lg:flex-row @lg:text-left">
        <img :src="auth.qr" width="176" height="176" alt="森空岛扫码登录二维码" class="rounded-lg [image-rendering:pixelated]" />
        <div aria-live="polite">
          <h3 class="font-semibold">{{ auth.stage === 'scanned' ? '已扫码，请在森空岛确认' : '使用森空岛 App 扫码' }}</h3>
          <p class="text-muted-foreground mt-1.5 text-sm leading-relaxed">请勿转发二维码。确认后会列出可连接的明日方舟角色。</p>
        </div>
      </div>
    </div>
    <div v-else-if="vm.ak && vm.tab === 'import' && auth.saved && !auth.stale && !auth.unavailable" class="mt-4 flex flex-wrap items-center gap-2 border-t pt-4">
      <Button size="sm" variant="outline" :disabled="!!vm.busy" @click="pass.refresh(true)">重新核对近 90 天</Button>
      <p class="text-muted-foreground text-sm">跳过临时缓存，逐池检查官网全部可见记录。</p>
    </div>
    <div v-else-if="!vm.ak && opened" class="mt-4 grid gap-5 border-t pt-4 @3xl:grid-cols-[minmax(0,500px)_minmax(14rem,1fr)] @4xl:gap-8">
      <div ref="screen" class="relative mx-auto h-[clamp(32rem,72vh,51rem)] w-full max-w-[500px] overflow-hidden rounded-xl bg-[#161922] max-sm:-mx-4 max-sm:w-[calc(100%+2rem)] max-sm:rounded-none">
        <iframe :key="generation" :title="site.title + '官方跃迁记录统计'" referrerpolicy="no-referrer"
          sandbox="allow-forms allow-scripts allow-same-origin allow-popups allow-popups-to-escape-sandbox allow-storage-access-by-user-activation"
          class="absolute inset-0 block max-h-none max-w-none origin-top-left border-none"
          :style="{ width: 100 / scale + '%', height: 100 / scale + '%', transform: 'scale(' + scale + ')' }"
          :src="address" @load="loading = false" />
      </div>
      <aside class="text-muted-foreground flex max-w-lg flex-col items-start gap-3 text-sm leading-relaxed">
        <div>
          <h3 class="text-foreground flex items-center gap-2 text-base font-semibold" aria-live="polite">
            <template v-if="loading"><Spinner />正在载入官方页…</template>
            <template v-else>{{ site.title }} · {{ site.label }}</template>
          </h3>
          <p class="mt-1 text-xs">{{ site.host }}</p>
        </div>
        <p>官方会话有效时，在此刷新即可。切换管家账号不会退出官方账号，请先核对角色。</p>
        <p>可查六类卡池，最近五星汇总最多 15 项，通常延迟 1 至 2 小时。管家无法读取登录信息，也不会把汇总写入逐抽档案。</p>
        <p>浏览器限制跨站登录时，请在新标签打开，可能需要再次登录。<template v-if="region === 'cn'">也可在微信「崩坏星穹铁道官方」小程序里查看跃迁记录统计。</template></p>
        <a class="text-(--line-text) underline underline-offset-4" :href="site.help" target="_blank" rel="noopener noreferrer">{{ site.label }}统计说明</a>
        <Button as="a" variant="outline" size="sm" :href="address" target="_blank" rel="noopener noreferrer">在新标签打开官方页<ExternalLinkIcon data-icon="inline-end" /></Button>
      </aside>
    </div>
  </section>
</template>
