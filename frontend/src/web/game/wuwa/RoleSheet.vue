<script setup>
import { computed, ref, watch } from 'vue'
import { ArrowLeftIcon, BookOpenIcon } from '@lucide/vue'
import { useWuwaRequest } from '../../../wuwa-api.js'
import RoleProgressPanel from '@/components/RoleProgressPanel.vue'
import { marksForPlay } from '../../../role-plays.js'
import { Button } from '@/components/ui/button'
import { Spinner } from '@/components/ui/spinner'
import Notice from '@/components/Notice.vue'
import RoleDialog from '@/components/RoleDialog.vue'
import RoleStar from '@/components/RoleStar.vue'
import { tintOf, wuwaArt } from '@/app/art.js'
import { readAt } from '@/app/format.js'
import { useWorkspace } from '@/app/workspace.js'
import Guide from './Guide.vue'
import PanelHead from './PanelHead.vue'
import RoleDetail from './RoleDetail.vue'
import { portraitOf, starId } from './roles.js'

/** One character: the panel, read from the game when opened, and the guide, which does not need it. */
const props = defineProps({ role: Object, roles: { type: Array, default: () => [] }, accountKey: { type: String, default: '' }, now: Number, favorites: { type: Object, required: true } })
const emit = defineEmits(['close', 'guide'])
const { mayLeave } = useWorkspace()
const shown = ref(null), view = ref('panel'), editing = ref(false), detail = ref(null), error = ref(''), loading = ref(false)
function reset() { detail.value = null; error.value = ''; loading.value = false }
const request = useWuwaRequest(() => props.accountKey, () => { reset(); if (props.role) emit('close') })
async function load() {
  const { role_id } = shown.value
  reset(); loading.value = true
  try {
    const pending = request.run(`roles/${encodeURIComponent(role_id)}`)
    const progressKey = request.key
    const answer = await pending
    // null: another request, a closed panel or a new account took its place.
    if (!answer || request.key !== progressKey) return
    if (String(answer.payload?.character_id) !== String(role_id)) throw new Error('返回的不是这个角色，请重试。')
    detail.value = { ...answer, progressKey, progressAttribute: shown.value.attribute || shown.value.attribute_name }
    loading.value = false
  } catch (failure) { error.value = failure.message; loading.value = false }
}
watch(() => props.role, role => { if (role) { shown.value = role; view.value = 'panel'; editing.value = false; load() } else { request.cancel(); reset() } })
watch(() => !!props.role && view.value === 'guide', reading => emit('guide', reading))
async function turn(next) { if (await mayLeave()) { view.value = next; editing.value = false } }
const name = computed(() => shown.value?.name || `角色 ${shown.value?.role_id}`)
const marks = computed(() => marksForPlay('wuthering_waves', detail.value, shown.value?.role_id, request.key))
const tags = computed(() => [shown.value.attribute || '属性未知', shown.value.star_level == null ? '星级未知' : `${shown.value.star_level} 星`])
const art = computed(() => ({ look: 'glow', scene: [wuwaArt(shown.value.name, 'scene')], figure: [wuwaArt(shown.value.name)], faces: portraitOf(shown.value), backdrop: wuwaArt(shown.value.name, 'smoke') }))
const guideRoles = computed(() => {
  const weapon = detail.value?.payload?.data?.weapon_data
  return weapon ? props.roles.map(role => role.role_id === shown.value?.role_id ? { ...role, weapon_data: weapon } : role) : props.roles
})
</script>
<template>
  <RoleDialog v-if="shown" game="wuthering_waves" :open="!!role" :name="name" :tags="tags" dot :tint="tintOf(shown.attribute)" :art="art" :wide="view === 'guide' || editing" :view="view" :note="view === 'panel' && detail?.fetched_at ? `读取于${readAt(detail.fetched_at, now)}` : ''" @close="async () => { if (await mayLeave()) emit('close') }">
    <Guide v-if="view === 'guide'" in-sheet :roles="guideRoles" :character-id="String(shown.role_id)" :character-name="shown.name" :attribute="shown.attribute || ''" />
    <template v-else>
      <PanelHead :data="detail?.payload?.data" :role="shown" :loading="loading" />
      <p v-if="loading" role="status" class="text-muted-foreground flex items-center gap-2 py-6"><Spinner />正在读取角色面板</p>
      <Notice v-if="error" class="mt-5" tone="error" title="面板读取失败">{{ error }}<template #action><Button size="sm" variant="outline" @click="load">重试</Button></template></Notice>
      <RoleProgressPanel v-if="detail" game="wuthering_waves" :response="detail" :character="shown.role_id" :request-key="request.key" :editing="editing" />
      <RoleDetail v-if="detail" :key="detail.progressKey" :data="detail.payload.data || {}" :marks="marks" :scope-key="accountKey" live @editing="value => editing = value" />
    </template>
    <template #actions><RoleStar v-if="favorites.available && starId(shown)" wide :on="favorites.has(starId(shown))" @toggle="favorites.toggle(starId(shown))" /><Button variant="secondary" class="border-border" @click="turn(view === 'guide' ? 'panel' : 'guide')"><component :is="view === 'guide' ? ArrowLeftIcon : BookOpenIcon" data-icon="inline-start" />{{ view === 'guide' ? '回到面板' : '培养攻略' }}</Button></template>
  </RoleDialog>
</template>
