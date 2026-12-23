<script setup>
import { computed, shallowRef, watch } from 'vue'
import { StarIcon } from '@lucide/vue'
import { roleId } from '../../../nte-roles.js'
import { Button } from '@/components/ui/button'
import RoleBanner from '@/components/RoleBanner.vue'
import { nteArt, tintOf } from '@/app/art.js'
import { Sheet, SheetContent, SheetDescription, SheetHeader, SheetTitle } from '@/components/ui/sheet'
import { Spinner } from '@/components/ui/spinner'
import { Tabs, TabsList, TabsTrigger } from '@/components/ui/tabs'
import Notice from '@/components/Notice.vue'
import { useWorkspace } from '@/app/workspace.js'
import GuideArticle from './GuideArticle.vue'
import RolePanel from './RolePanel.vue'
import Thumb from './Thumb.vue'
import { guideOf, rolePictures, show } from './model.js'

const props = defineProps({ role: Object, roles: { type: Array, required: true }, favorites: { type: Object, required: true }, catalog: { type: Object, required: true } })
const part = defineModel('part', { type: String })
const emit = defineEmits(['close', 'role', 'browse'])
const { mayLeave } = useWorkspace()
// The last character stays while the sheet slides out.
const shown = shallowRef(null)
watch(() => props.role, role => { if (role) shown.value = role }, { immediate: true })
const id = computed(() => roleId(shown.value)), { data: catalog, loading, error, load } = props.catalog
watch([() => !!props.role, part], ([open, tab]) => { if (open && tab === 'guide') load() }, { immediate: true })
const guide = computed(() => catalog.value && id.value ? guideOf(catalog.value.guides || [], id.value, props.roles) : null)
const starred = computed(() => props.favorites.has(id.value))
</script>
<template>
  <Sheet :open="!!role" @update:open="async open => { if (!open && await mayLeave()) emit('close') }">
    <SheetContent class="gap-0 data-[side=right]:w-full data-[side=right]:sm:max-w-2xl">
      <template v-if="shown">
        <RoleBanner :candidates="[nteArt(shown.name, 'poster')]" :tint="tintOf(shown.element)" />
        <SheetHeader class="relative border-b px-5 pt-4 pb-3">
          <div class="flex items-center gap-3.5 pr-8"><Thumb :candidates="rolePictures(shown)" :name="shown.name || ''" class="size-14 text-xl" /><div class="min-w-0"><SheetTitle class="title text-2xl leading-snug md:text-3xl [overflow-wrap:anywhere]">{{ shown.name || '未命名角色' }}</SheetTitle><SheetDescription>品质 {{ show(shown.quality) }}，元素 {{ show(shown.element) }}</SheetDescription></div></div>
          <div class="mt-3 flex flex-wrap items-center justify-between gap-2"><Tabs v-model="part"><TabsList aria-label="角色详情的内容"><TabsTrigger value="panel" class="px-3">我的面板</TabsTrigger><TabsTrigger value="guide" class="px-3" :disabled="!id">培养攻略</TabsTrigger></TabsList></Tabs><Button size="sm" variant="outline" :aria-pressed="starred" :disabled="!favorites.available || !id" @click="favorites.toggle(id)"><StarIcon data-icon="inline-start" :class="starred && 'fill-current'" />{{ starred ? '已收藏' : '收藏' }}</Button></div>
        </SheetHeader>
        <div class="line-nte flex-1 overflow-y-auto overscroll-contain px-5 py-5">
          <RolePanel v-if="part !== 'guide' || !id" :key="id || shown.name" :role="shown" />
          <template v-else>
            <p v-if="loading" role="status" class="text-muted-foreground flex items-center gap-2 py-6"><Spinner />正在读取攻略目录</p>
            <Notice v-else-if="error" tone="error">{{ error }}<template #action><Button size="sm" variant="outline" @click="load">重新读取</Button></template></Notice>
            <GuideArticle v-else-if="guide" :key="guide.id" in-sheet :guide="guide" :catalog="catalog" :roles="roles" @role="value => emit('role', value)" />
            <Notice v-else-if="catalog" title="还没有这个角色的攻略">没有找到确认属于这个角色形态的攻略。同名或其他形态的资料不会拿来代替。<template #action><Button size="sm" variant="outline" @click="emit('browse')">浏览全部攻略</Button></template></Notice>
          </template>
        </div>
      </template>
    </SheetContent>
  </Sheet>
</template>
