<script setup>
import { onMounted, ref } from 'vue'
import { ChevronDownIcon, RefreshCwIcon } from '@lucide/vue'
import { setThemeMode, themeMode } from '../../theme.js'
import { Button } from '@/components/ui/button'
import { ToggleGroup, ToggleGroupItem } from '@/components/ui/toggle-group'
import { confirm } from '@/app/confirm.js'
import { readAt } from '@/app/format.js'
import { lazyPage } from '@/app/lazy-page.js'
import { useWorkspace } from '@/app/workspace.js'
import { refocus } from './focus.js'
import SettingRow from './SettingRow.vue'
import SettingsPanel from './SettingsPanel.vue'

/** What concerns the site itself: its appearance, its updates and who is signed in. */
const SystemUpdateDialog = lazyPage(() => import('@/shell/SystemUpdateDialog.vue'))
const { state, route, now, isAdmin, endSession } = useWorkspace()
// #/sessions was a page of its own in the former interface; here it opens this part of the page.
const wanted = route.value.section === 'sessions', open = ref(wanted), busy = ref(''), error = ref(''), updating = ref(false), panel = ref(null)
async function revoke(session, name) {
  if (busy.value || !await confirm({ title: `撤销${name}？`, text: '使用它的设备需要重新登录。如果是当前设备，会立即退出。', action: '撤销会话' })) return
  busy.value = session.session_id
  error.value = await endSession(session.session_id); busy.value = ''; refocus(() => panel.value)
}
const nameOf = session => `${readAt(session.created_at, now.value)} 登录的会话`
onMounted(() => { if (wanted) panel.value?.scrollIntoView({ block: 'start' }) })
</script>
<template>
  <div ref="panel" tabindex="-1" class="min-w-0 scroll-mt-6 outline-none"><SettingsPanel title="网站">
    <SettingRow name="外观" note="记在这台设备上"><ToggleGroup :model-value="themeMode" type="single" variant="outline" aria-label="外观" @update:model-value="mode => { if (mode) setThemeMode(mode) }"><ToggleGroupItem v-for="[mode, label] in [['dark', '深色'], ['light', '浅色'], ['auto', '跟随系统']]" :key="mode" :value="mode">{{ label }}</ToggleGroupItem></ToggleGroup></SettingRow>
    <SettingRow v-if="isAdmin" name="系统更新" note="更新时网站会短暂打不开"><Button variant="outline" aria-haspopup="dialog" @click="updating = true"><RefreshCwIcon data-icon="inline-start" />检查更新</Button></SettingRow>
    <SettingRow name="登录会话" :note="state.sessions.length ? `登录过本站的设备，共 ${state.sessions.length} 个` : '正在读取会话'">
      <Button variant="outline" :aria-expanded="open" @click="open = !open">{{ open ? '收起' : '查看会话' }}<ChevronDownIcon data-icon="inline-end" class="transition-transform" :class="open && 'rotate-180'" /></Button>
      <template v-if="open" #more>
        <p v-if="error" role="alert" class="text-destructive pb-2">{{ error }}</p>
        <ul><li v-for="session in state.sessions" :key="session.session_id" class="flex min-h-11 items-center justify-between gap-3 border-t py-1.5"><p class="flex flex-wrap items-baseline gap-x-3"><span class="font-medium">{{ readAt(session.created_at, now) }} 登录</span><span class="text-muted-foreground text-[13px]">{{ readAt(session.expires_at, now) }} 过期</span></p><Button size="sm" variant="ghost" class="text-muted-foreground" :disabled="!!busy" :aria-label="`撤销${nameOf(session)}`" @click="revoke(session, nameOf(session))">{{ busy === session.session_id ? '正在撤销' : '撤销' }}</Button></li></ul>
      </template>
    </SettingRow>
    <SystemUpdateDialog v-if="updating && isAdmin" @close="updating = false" />
  </SettingsPanel></div>
</template>
