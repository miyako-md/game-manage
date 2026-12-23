<script setup>
import { computed, onBeforeUnmount, ref, watch } from 'vue'
import { ArrowLeftIcon, SearchIcon } from '@lucide/vue'
import { characterId } from '../../../character-search.js'
import { requestResponse } from '../../../http-client.js'
import { guideIcon } from '../../../wuwa-icons.js'
import { Button } from '@/components/ui/button'
import { Checkbox } from '@/components/ui/checkbox'
import { InputGroup, InputGroupAddon, InputGroupInput } from '@/components/ui/input-group'
import { Sheet, SheetContent, SheetDescription, SheetHeader, SheetTitle } from '@/components/ui/sheet'
import OutLink from '@/components/OutLink.vue'
import GameIcon from './GameIcon.vue'
import Guide from './Guide.vue'
import { browseGuides, formLabel, formNote, ownedRoles, timeText } from './guides.js'

/** All public guides, owned or not. A second list names community pages nobody has checked yet. */
const props = defineProps({ roles: { type: Array, default: () => [] } })
const open = defineModel('open', { type: Boolean }), emit = defineEmits(['role'])
const search = ref(''), ownedOnly = ref(false), chosen = ref('')
const guides = computed(() => browseGuides({ search: search.value, ownedOnly: ownedOnly.value, roles: props.roles })), guide = computed(() => guides.value.find(item => item.id === chosen.value))
watch([search, ownedOnly], () => { chosen.value = '' }, { flush: 'sync' })
const posts = ref([]), checked = ref(''), state = ref('idle'), controller = new AbortController()
onBeforeUnmount(() => controller.abort())
watch(open, async now => {
  if (!now || state.value !== 'idle') return
  state.value = 'loading'
  try {
    const response = await requestResponse('/api/public/wuwa/guides/discovery', { signal: controller.signal })
    if (!response.ok) throw new Error()
    const data = await response.json()
    posts.value = data.new_posts.filter(post => /^https:\/\/gachage\.win\/zh\/wuwa\/characters\/[a-z0-9-]+\/$/.test(post?.url)); checked.value = data.checked_at || ''; state.value = 'ready'
  } catch { state.value = 'failed' }
})
</script>
<template>
  <Sheet v-model:open="open">
    <SheetContent class="gap-0 data-[side=right]:w-full data-[side=right]:sm:max-w-2xl">
      <SheetHeader class="border-b px-5 py-4 pr-12"><SheetTitle class="text-xl">公开角色攻略</SheetTitle><SheetDescription>按角色形态收录。每条建议都写明来源和核对情况。</SheetDescription></SheetHeader>
      <div v-if="guide" class="line-wuthering_waves flex-1 overflow-y-auto overscroll-contain px-5 py-5">
        <div class="mb-4 flex flex-wrap gap-2"><Button size="sm" variant="outline" @click="chosen = ''"><ArrowLeftIcon data-icon="inline-start" />全部角色</Button><Button v-for="role in ownedRoles(guide, roles)" :key="characterId(role)" size="sm" variant="outline" @click="emit('role', role)">我的{{ formLabel(role) }}</Button></div>
        <Guide :key="guide.id" :roles="roles" :character-id="guide.id" :character-name="guide.name" :attribute="guide.attribute" />
      </div>
      <div v-else class="flex-1 overflow-y-auto overscroll-contain px-5 py-5">
        <div class="flex flex-wrap items-center gap-x-4 gap-y-2"><InputGroup class="w-full sm:w-64"><InputGroupAddon><SearchIcon aria-hidden="true" /></InputGroupAddon><InputGroupInput v-model="search" type="search" aria-label="搜索攻略" placeholder="名称、别名、拼音或首字母" /></InputGroup><label class="flex min-h-8 items-center gap-2"><Checkbox v-model="ownedOnly" />只看已拥有</label><span class="text-muted-foreground ml-auto text-[13px]" role="status">{{ guides.length }} 个角色形态</span></div>
        <p v-if="!guides.length" class="text-muted-foreground mt-3 border-y py-6">没有匹配的攻略。缺少攻略的形态不会套用同名角色的资料。</p>
        <ul class="mt-3 grid gap-x-6 border-t sm:grid-cols-2"><li v-for="item in guides" :key="item.id" class="border-b"><button type="button" class="hover:bg-muted/60 focus-visible:ring-ring/50 flex min-h-12 w-full items-center gap-3 rounded-sm py-1.5 text-left outline-none focus-visible:ring-3" @click="chosen = item.id"><GameIcon :src="guideIcon(item.id, item.name)" :name="item.name" /><span class="min-w-0 flex-1"><span class="block font-medium">{{ formLabel(item) }}</span><span class="text-muted-foreground text-[13px]">{{ formNote(item) }}</span></span><span v-if="ownedRoles(item, roles).length" class="text-ok text-[13px]">已拥有</span></button></li></ul>
        <details class="mt-5"><summary class="cursor-pointer font-medium">社区新页面（{{ posts.length }} 篇，还没有核对）</summary><p class="text-muted-foreground mt-2 text-[13px]">{{ state === 'failed' ? '暂时无法读取新页面。' : state === 'loading' ? '正在读取。' : checked ? `上次检查是 ${timeText(checked)}。` : '还没有检查记录。' }}没有核对的资料不会覆盖现有攻略。</p><ul><li v-for="post in posts" :key="post.url" class="border-b py-2"><OutLink :href="post.url" class="pointer-coarse:min-h-11 pointer-coarse:items-center">{{ post.title }}</OutLink></li></ul></details>
      </div>
    </SheetContent>
  </Sheet>
</template>
