<script setup>
import { computed, nextTick, onMounted, ref, watch } from 'vue'
import { filterGuides, ownedGuideRoles } from '../../../guide-search.js'
import { nteGuideIcon } from '../../../nte-icons.js'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Spinner } from '@/components/ui/spinner'
import Block from '@/components/Block.vue'
import Notice from '@/components/Notice.vue'
import GuideArticle from './GuideArticle.vue'
import Thumb from './Thumb.vue'
import { guideCoverage, guideMeta } from './model.js'

/** Every public guide: the characters on the left, the chosen one on the right. */
const props = defineProps({ catalog: { type: Object, required: true }, roles: { type: Array, required: true } })
const emit = defineEmits(['role'])
const { data, loading, error, load } = props.catalog
onMounted(load)
const search = ref(''), ownedOnly = ref(false), chosen = ref(''), strip = ref(null)
const all = computed(() => data.value?.guides || []), reviewed = computed(() => all.value.filter(guide => guide.status === 'reviewed').length)
const guides = computed(() => filterGuides('nte', all.value.filter(guide => !ownedOnly.value || ownedGuideRoles('nte', guide, props.roles).length > 0), search.value))
const guide = computed(() => all.value.find(row => row.id === chosen.value) || guides.value[0] || null)
// On a phone the characters form one row; the chosen one stays in view. Only the row moves.
watch(() => guide.value?.id, async () => {
  await nextTick()
  const row = strip.value, item = row?.querySelector('[aria-current=true]')
  if (item) row.scrollLeft += item.getBoundingClientRect().left - row.getBoundingClientRect().left - (row.clientWidth - item.offsetWidth) / 2
})
</script>
<template>
  <Block title="角色攻略" :note="all.length ? `${all.length} 名角色，${reviewed} 名有完整摘要` : ''">
    <p v-if="loading" role="status" class="text-muted-foreground flex items-center gap-2 py-6"><Spinner />正在读取攻略目录</p>
    <Notice v-else-if="error" tone="error">{{ error }}<template #action><Button size="sm" variant="outline" @click="load">重新读取</Button></template></Notice>
    <div v-else-if="data" class="grid items-start gap-x-8 gap-y-4 lg:grid-cols-[16rem_minmax(0,1fr)]">
      <div class="min-w-0 lg:sticky lg:top-20">
        <Input v-model="search" type="search" aria-label="查找攻略" placeholder="名称、别名、拼音、属性或定位" autocomplete="off" />
        <div class="flex min-h-10 items-center justify-between gap-2"><Button size="sm" :variant="ownedOnly ? 'secondary' : 'ghost'" :aria-pressed="ownedOnly" @click="ownedOnly = !ownedOnly">只看我拥有的</Button><span class="text-muted-foreground text-[13px]" role="status">{{ guides.length }} 名</span></div>
        <p v-if="!guides.length" class="text-muted-foreground border-t py-4">{{ ownedOnly && !roles.length ? '还没有你的角色数据。同步后再用这个筛选。' : '没有匹配的角色，换个关键词试试。' }}</p>
        <ul v-else ref="strip" class="flex gap-2 overflow-x-auto overscroll-contain pb-2 lg:max-h-[calc(100dvh-14rem)] lg:flex-col lg:gap-0 lg:overflow-y-auto lg:border-t lg:pb-0">
          <li v-for="row in guides" :key="row.id" class="shrink-0 lg:border-b"><button type="button" class="hover:bg-muted focus-visible:ring-ring/50 aria-[current=true]:bg-muted flex w-full items-center gap-2.5 rounded-md p-2 text-left outline-none focus-visible:ring-3 focus-visible:ring-inset max-lg:border lg:rounded-none" :aria-current="guide?.id === row.id" @click="chosen = row.id"><Thumb :candidates="[nteGuideIcon(row.name)]" :name="row.name" class="size-9" /><span class="min-w-0"><span class="block font-medium">{{ row.name }}</span><span class="text-muted-foreground block text-xs whitespace-nowrap">{{ [guideMeta(row), guideCoverage(row)].filter(Boolean).join('，') }}</span></span></button></li>
        </ul>
      </div>
      <GuideArticle v-if="guide" :key="guide.id" :guide="guide" :catalog="data" :roles="roles" @role="id => emit('role', id)" />
    </div>
  </Block>
</template>
