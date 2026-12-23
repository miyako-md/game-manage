<script setup>
import { computed, ref, watch } from 'vue'
import { useWuwaRequest } from '../../../wuwa-api.js'
import { Button } from '@/components/ui/button'
import { Sheet, SheetContent, SheetDescription, SheetHeader, SheetTitle } from '@/components/ui/sheet'
import { Spinner } from '@/components/ui/spinner'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import Notice from '@/components/Notice.vue'
import RoleBanner from '@/components/RoleBanner.vue'
import { tintOf, wuwaArt } from '@/app/art.js'
import { readAt } from '@/app/format.js'
import { useWorkspace } from '@/app/workspace.js'
import Guide from './Guide.vue'
import RoleDetail from './RoleDetail.vue'

/** One character: the panel, read from the game when opened, and the guide, which does not need it. */
const props = defineProps({ role: Object, roles: { type: Array, default: () => [] }, accountKey: { type: String, default: '' }, now: Number })
const emit = defineEmits(['close', 'guide'])
const { mayLeave } = useWorkspace()
const shown = ref(null), tab = ref('panel'), detail = ref(null), error = ref(''), loading = ref(false)
function reset() { detail.value = null; error.value = ''; loading.value = false }
const request = useWuwaRequest(() => props.accountKey, () => { reset(); if (props.role) emit('close') })
async function load() {
  const { role_id } = shown.value
  reset(); loading.value = true
  try {
    const answer = await request.run(`roles/${encodeURIComponent(role_id)}`)
    // null: another request, a closed sheet or a new account took its place.
    if (!answer) return
    if (String(answer.payload?.character_id) !== String(role_id)) throw new Error('返回的不是这个角色，请重试。')
    detail.value = answer; loading.value = false
  } catch (failure) { error.value = failure.message; loading.value = false }
}
watch(() => props.role, role => { if (role) { shown.value = role; tab.value = 'panel'; load() } else { request.cancel(); reset() } })
watch(() => !!props.role && tab.value === 'guide', reading => emit('guide', reading))
const guideRoles = computed(() => {
  const weapon = detail.value?.payload?.data?.weapon_data
  return weapon ? props.roles.map(role => role.role_id === shown.value?.role_id ? { ...role, weapon_data: weapon } : role) : props.roles
})
</script>
<template>
  <Sheet :open="!!role" @update:open="async open => { if (!open && await mayLeave()) emit('close') }">
    <SheetContent class="gap-0 data-[side=right]:w-full data-[side=right]:sm:max-w-2xl">
      <template v-if="shown">
        <RoleBanner :candidates="[wuwaArt(shown.name, 'scene'), wuwaArt(shown.name)]" :tint="tintOf(shown.attribute)" />
        <SheetHeader class="relative border-b px-5 py-4 pr-12"><SheetTitle class="title text-2xl md:text-3xl [overflow-wrap:anywhere]">{{ shown.name || `角色 ${shown.role_id}` }}</SheetTitle><SheetDescription>{{ detail?.fetched_at ? `面板读取于 ${readAt(detail.fetched_at, now)}` : loading ? '正在读取面板' : '角色面板和培养攻略' }}</SheetDescription></SheetHeader>
        <Tabs v-model="tab" class="line-wuthering_waves min-h-0 flex-1 gap-0">
          <div class="px-5 pt-4"><TabsList aria-label="角色详情"><TabsTrigger value="panel" class="px-4">角色面板</TabsTrigger><TabsTrigger value="guide" class="px-4">培养攻略</TabsTrigger></TabsList></div>
          <TabsContent value="panel" class="overflow-y-auto overscroll-contain px-5 py-5">
            <p v-if="loading" role="status" class="text-muted-foreground flex items-center gap-2 py-6"><Spinner />正在读取角色面板</p>
            <Notice v-if="error" tone="error" title="面板读取失败">{{ error }}<template #action><Button size="sm" variant="outline" @click="load">重试</Button></template></Notice>
            <RoleDetail v-if="detail" :key="shown.role_id" :data="detail.payload.data || {}" :scope-key="accountKey" live />
          </TabsContent>
          <TabsContent value="guide" class="overflow-y-auto overscroll-contain px-5 py-5"><Guide :roles="guideRoles" :character-id="String(shown.role_id)" :character-name="shown.name" :attribute="shown.attribute || ''" /></TabsContent>
        </Tabs>
      </template>
    </SheetContent>
  </Sheet>
</template>
