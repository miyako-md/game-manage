<script setup>
import { computed } from 'vue'
import { CheckIcon } from '@lucide/vue'
import { DAY_MS } from '../../calendar.js'
import { guideFit } from '../../guide-fit.js'
import Notice from '@/components/Notice.vue'

/**
 * Where a guide comes from and how it matches the reader's own characters (guide-fit.js).
 * `reviewed` guides were checked against the original; `updated` means the original changed since.
 */
const props = defineProps({ game: { type: String, required: true }, guide: Object, roles: Array, source: String, version: String, checked: String, coverage: String, published: String, updated: Boolean, reviewed: Boolean })
const old = computed(() => props.checked && Date.now() - Date.parse(props.checked.slice(0, 10) + 'T00:00:00+08:00') >= 90 * DAY_MS)
const fit = computed(() => props.reviewed ? guideFit(props.game, props.guide, props.roles) : null)
const facts = computed(() => [props.coverage, props.version || '版本未确认', props.source || '来源未标注', props.checked ? `核对于 ${props.checked.slice(0, 10)}` : '核对日期未确认', props.published].filter(Boolean).join('，'))
</script>
<template>
  <section class="bg-muted/60 rounded-md px-3.5 py-3" aria-label="攻略依据与阵容匹配">
    <p class="text-muted-foreground text-[13px]">{{ facts }}</p>
    <Notice v-if="updated" tone="warning" class="mt-2">原帖有更新，还没有核对。以下内容来自已收录的版本。</Notice>
    <Notice v-else-if="old" class="mt-2">距上次核对已满 90 天，请确认是否适用当前版本。</Notice>
    <p v-if="!fit" class="mt-2">还没有可以核对的阵容推荐，请看原帖。</p>
    <template v-else-if="fit.teams.length || fit.weapons.length">
      <div class="mt-3 grid gap-x-8 gap-y-3 sm:grid-cols-2">
        <div v-if="fit.teams.length"><h4 class="font-medium">{{ fit.hasRoster ? '配队，按你拥有的角色数排序' : '参考配队' }}</h4><ul><li v-for="(team, index) in fit.teams" :key="index" class="flex flex-wrap items-baseline gap-x-3 border-b py-1.5"><b v-if="fit.hasRoster" class="font-semibold">{{ team.matched.length }} / {{ team.names.length }}</b><span v-for="name in team.names" :key="name" class="inline-flex items-center gap-0.5" :class="!team.matched.includes(name) && fit.hasRoster && 'text-muted-foreground'"><CheckIcon v-if="team.matched.includes(name)" class="text-ok size-3.5" aria-label="已拥有" />{{ name }}</span></li></ul></div>
        <div v-if="fit.weapons.length"><h4 class="font-medium">{{ game === 'nte' ? '弧盘' : '武器' }}参考</h4><ul class="flex flex-wrap gap-x-3 gap-y-1 py-1.5"><li v-for="item in fit.weapons" :key="item.name" class="inline-flex items-center gap-0.5"><CheckIcon v-if="item.owned" class="text-ok size-3.5" aria-label="已佩戴" />{{ item.name }}</li></ul></div>
      </div>
      <p class="text-muted-foreground mt-2 text-[13px]">{{ fit.hasRoster ? '对勾表示你的角色数据里有。' : '还没有你的角色数据，先显示公开推荐。' }}{{ !fit.weapons.length ? '' : fit.hasWeapons ? '装备只和已知的佩戴记录比较，没有对勾不代表没有。' : '还没有可以比较的佩戴记录。' }}</p>
    </template>
    <p v-else class="mt-2">这篇攻略还没有整理出可以直接匹配的阵容，请看下面的内容。</p>
  </section>
</template>
