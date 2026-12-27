<script setup>
import { computed, defineAsyncComponent, ref, watch } from 'vue'
import { ArrowLeftIcon, BookOpenIcon, RefreshCwIcon } from '@lucide/vue'
import { gachaArtwork, operatorImage } from '../../../endfield-reports.js'
import { getSklandOperator } from '../../../endfield-tools-api.js'
import { Button } from '@/components/ui/button'
import { Spinner } from '@/components/ui/spinner'
import Notice from '@/components/Notice.vue'
import RoleDialog from '@/components/RoleDialog.vue'
import RoleHead from '@/components/RoleHead.vue'
import RoleStar from '@/components/RoleStar.vue'
import { readAt } from '@/app/format.js'
import { artOf } from './art.js'
import Loadout from './Loadout.vue'
import RoleProgressPanel from '@/components/RoleProgressPanel.vue'
import { matchesOperator } from '../../../role-progress.js'
import { nameOf, shown } from './profile.js'
import { rarityTint } from './rarity.js'
import { readable, useRequest } from './requests.js'

/** One operator with equipment and skills, read when opened. The profile's own time is never used for it. */
const props = defineProps({ operator: { type: Object, default: null }, operators: { type: Array, default: () => [] }, favorites: { type: Object, required: true } })
const emit = defineEmits(['close'])
const OperatorGuide = defineAsyncComponent(() => import('./OperatorGuide.vue'))
const { data, busy, error, load, reset } = useRequest((signal, id) => getSklandOperator(id, signal))
const shownOperator = ref(null), view = ref('panel')
watch(() => props.operator?.id, id => {
  // A closed panel keeps its text while it fades out; an answer still on its way is dropped.
  reset(); view.value = 'panel'
  if (id) { shownOperator.value = props.operator; load(id) }
})
const detail = computed(() => {
  const item = data.value?.operator || data.value?.payload
  return matchesOperator(shownOperator.value, item) ? item : null
})
const problem = computed(() => error.value || readable(data.value?.error) || (data.value && !detail.value && !busy.value ? '暂时无法读取这名干员的配装。' : ''))
const name = computed(() => detail.value?.name || shownOperator.value?.name || '干员')
const tags = computed(() => [shownOperator.value.rarity == null ? '稀有度未知' : `${shownOperator.value.rarity} 星`, ...[shownOperator.value.profession, shownOperator.value.property].map(nameOf).filter(value => value !== '未知')])
// Until the equipment is read, what the roster knows stands there.
const known = computed(() => ({ ...shownOperator.value, ...Object.fromEntries(Object.entries(detail.value || {}).filter(([, value]) => value != null)) }))
const numbers = computed(() => [['等级', known.value.level], ['潜能', known.value.potential], ['精英阶段', known.value.evolve_phase ?? known.value.phase]])
const gear = computed(() => {
  const weapon = detail.value?.weapon
  if (!weapon) return { label: '武器', name: '未知', note: busy.value ? '正在读取' : detail.value ? '来源没有提供装备的武器' : '' }
  return { label: '武器', name: nameOf(weapon), note: `${weapon.level == null ? '等级未知' : `${weapon.level} 级`}，精炼 ${shown(weapon.refine_level)}`, pictures: [operatorImage(weapon.icon_url), gachaArtwork(weapon, 'weapon')].filter(Boolean) }
})
const art = computed(() => ({ look: 'plate', ...artOf(shownOperator.value) }))
const readTime = computed(() => busy.value ? '正在读取配装' : !detail.value ? '' : data.value.fetched_at ? `配装同步于${readAt(data.value.fetched_at, Date.now())}` : '来源没有提供配装的时间')
// The opened operator is the only one whose weapon is known, so it alone can be compared with a guide.
const roster = computed(() => detail.value?.weapon ? props.operators.map(role => role.id === shownOperator.value.id ? { ...role, weapon: detail.value.weapon } : role) : props.operators)
</script>
<template>
  <RoleDialog v-if="shownOperator" game="endfield" :open="!!operator" :name="name" :tags="tags" :tint="rarityTint(shownOperator.rarity)" :art="art" :wide="view === 'guide'" :view="view" :note="readTime" @close="emit('close')">
    <OperatorGuide v-if="view === 'guide'" :name="name" :operators="roster" />
    <template v-else>
      <RoleHead :numbers="numbers" :gear="gear" />
      <Notice v-if="problem || data?.stale" class="mt-4" :title="detail ? '配装没有更新' : '配装读取失败'">{{ problem }}{{ detail ? '正在显示上次读取的配装。' : '' }}</Notice>
      <p v-if="busy && !detail" role="status" class="text-muted-foreground flex items-center gap-2 py-6"><Spinner />正在读取配装</p>
      <RoleProgressPanel v-if="detail && !busy && !error" game="endfield" :response="data" :character="shownOperator.id" />
      <Loadout v-if="detail" :operator="detail" />
    </template>
    <template #actions>
      <RoleStar v-if="favorites.available && shownOperator.id" wide :on="favorites.has(shownOperator.id)" @toggle="favorites.toggle(shownOperator.id)" />
      <Button variant="secondary" class="border-border" @click="view = view === 'guide' ? 'panel' : 'guide'"><component :is="view === 'guide' ? ArrowLeftIcon : BookOpenIcon" data-icon="inline-start" />{{ view === 'guide' ? '回到面板' : '培养攻略' }}</Button>
      <Button variant="secondary" class="border-border" :disabled="busy" @click="load(shownOperator.id)"><RefreshCwIcon data-icon="inline-start" />重新读取</Button>
    </template>
  </RoleDialog>
</template>
