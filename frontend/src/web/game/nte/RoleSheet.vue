<script setup>
import { computed, ref, shallowRef, watch } from 'vue'
import { ArrowLeftIcon, ArrowLeftRightIcon, BookOpenIcon, StarIcon } from '@lucide/vue'
import { roleId } from '../../../nte-roles.js'
import { Button } from '@/components/ui/button'
import { Spinner } from '@/components/ui/spinner'
import Notice from '@/components/Notice.vue'
import RoleDialog from '@/components/RoleDialog.vue'
import { tintOf } from '@/app/art.js'
import { readAt } from '@/app/format.js'
import { useWorkspace } from '@/app/workspace.js'
import { useGame } from '../use-game.js'
import GuideArticle from './GuideArticle.vue'
import RolePanel from './RolePanel.vue'
import Thumb from './Thumb.vue'
import { guideOf, roleKey, rolePictures } from './model.js'
import { panelArt } from './role-art.js'

const props = defineProps({ role: Object, roles: { type: Array, required: true }, favorites: { type: Object, required: true }, catalog: { type: Object, required: true } })
const part = defineModel('part', { type: String })
const emit = defineEmits(['close', 'role', 'browse', 'compare'])
const { mayLeave } = useWorkspace(), { snapshots, now } = useGame()
// The last character stays while the panel fades out.
const shown = shallowRef(null), picking = ref(false), editing = ref(false)
watch(() => props.role, (role, before) => { if (role) shown.value = role; if (roleId(role) !== roleId(before)) picking.value = editing.value = false }, { immediate: true })
const id = computed(() => roleId(shown.value)), { data: catalog, loading, error, load } = props.catalog
const view = computed(() => part.value === 'guide' && id.value ? 'guide' : 'panel')
watch([() => !!props.role, part], ([open, tab]) => { if (open && tab === 'guide') load() }, { immediate: true })
async function turn(next) { if (await mayLeave()) { part.value = next; editing.value = picking.value = false } }
const guide = computed(() => catalog.value && id.value ? guideOf(catalog.value.guides || [], id.value, props.roles) : null)
// The face pressed goes away with the tray, so the button takes the focus the comparison will give back.
const asking = ref(null)
function compareWith(other) { asking.value?.$el.focus(); picking.value = false; emit('compare', other) }
const starred = computed(() => props.favorites.has(id.value)), others = computed(() => props.roles.filter(role => role !== props.role))
const readTime = computed(() => snapshots.value.roles?.fetched_at)
</script>
<template>
  <RoleDialog v-if="shown" game="nte" :open="!!role" :name="shown.name || '未命名角色'" :tags="[shown.element || '元素未知', shown.quality ? `${shown.quality} 级` : '品质未知']" dot :tint="tintOf(shown.element)" :art="panelArt(shown)" :wide="view === 'guide' || editing" :view="view" :note="view === 'panel' && readTime ? `读取于${readAt(readTime, now)}` : ''" @close="async () => { if (await mayLeave()) emit('close') }">
    <RolePanel v-if="view === 'panel'" :key="id || shown.name" :role="shown" @editing="value => editing = value" />
    <div v-else>
      <p v-if="loading" role="status" class="text-muted-foreground flex items-center gap-2 py-6"><Spinner />正在读取攻略目录</p>
      <Notice v-else-if="error" tone="error">{{ error }}<template #action><Button size="sm" variant="outline" @click="load">重新读取</Button></template></Notice>
      <GuideArticle v-else-if="guide" :key="guide.id" in-sheet :guide="guide" :catalog="catalog" :roles="roles" @role="value => emit('role', value)" />
      <Notice v-else-if="catalog" title="还没有这个角色的攻略">没有找到确认属于这个角色形态的攻略。同名或其他形态的资料不会拿来代替。<template #action><Button size="sm" variant="outline" @click="emit('browse')">浏览全部攻略</Button></template></Notice>
    </div>
    <template v-if="picking" #tray><ul aria-label="选择对比的角色" class="-mx-1.5 grid border-b max-h-49 grid-cols-[repeat(auto-fill,minmax(4.25rem,1fr))] overflow-y-auto overscroll-contain py-2"><li v-for="other in others" :key="roleKey(other, roles)"><button type="button" class="hover:bg-muted focus-visible:ring-ring/50 flex w-full flex-col items-center gap-1 rounded-md px-1 py-1.5 text-center text-[12.5px] leading-tight outline-none focus-visible:ring-3 focus-visible:ring-inset" :aria-label="`和${other.name || '未命名角色'}对比`" @click="compareWith(other)"><Thumb :candidates="rolePictures(other)" :name="other.name || ''" class="size-11 rounded-full" /><span class="line-clamp-2 [overflow-wrap:anywhere]">{{ other.name || '未命名角色' }}</span></button></li></ul></template>
    <template #actions>
      <Button variant="secondary" class="border-border aria-pressed:border-[#eab308]/45 aria-pressed:bg-[#eab308]/12" :aria-pressed="starred" :disabled="!favorites.available || !id" @click="favorites.toggle(id)"><StarIcon data-icon="inline-start" :class="starred && 'fill-[#eab308] text-[#eab308]'" />{{ starred ? '已收藏' : '收藏' }}</Button>
      <Button v-if="view === 'panel' && others.length" ref="asking" variant="secondary" class="border-border" :aria-expanded="picking" @click="picking = !picking"><ArrowLeftRightIcon data-icon="inline-start" /><span><span class="max-sm:sr-only">和别人</span>对比</span></Button>
      <Button variant="secondary" class="border-border" :disabled="!id" @click="turn(view === 'guide' ? 'panel' : 'guide')"><component :is="view === 'guide' ? ArrowLeftIcon : BookOpenIcon" data-icon="inline-start" />{{ view === 'guide' ? '回到面板' : '培养攻略' }}</Button>
    </template>
  </RoleDialog>
</template>
