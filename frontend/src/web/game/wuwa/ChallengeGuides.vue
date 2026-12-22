<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { requestJson } from '../../../http-client.js'
import { challengeGuides, challengeGuideUpdatedAt, mergeTowerGuides, previousTowerGuides, selectChallengeGuides } from '../../../wuwa-challenge-guides.js'
import { guideSourceUrl } from '../../../wuwa-guides.js'
import { namedIcon, safeWuwaIcon } from '../../../wuwa-icons.js'
import { Button } from '@/components/ui/button'
import { Select, SelectContent, SelectGroup, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Spinner } from '@/components/ui/spinner'
import Notice from '@/components/Notice.vue'
import OutLink from '@/components/OutLink.vue'
import { useGame } from '../use-game.js'
import GameIcon from './GameIcon.vue'
import GuideLineups from './GuideLineups.vue'
import { timeText } from './guides.js'

/** Community guides of one mode. Tower guides belong to one period, because its buffs change with it. */
const props = defineProps({ mode: { type: String, required: true }, bosses: { type: Array, default: () => [] } })
const { isAdmin, now } = useGame(), canCheck = computed(() => props.mode === 'tower' && isAdmin.value)
const boss = ref('all'), remote = ref(null), loading = ref(false), failed = ref(false)
let alive = true
onBeforeUnmount(() => { alive = false })
async function load(check = false) {
  loading.value = check; failed.value = false
  try { const data = await requestJson(check ? '/api/wuwa/guides/tower/check' : '/api/wuwa/guides/tower', check ? { method: 'POST' } : {}); if (alive && Array.isArray(data?.guides)) remote.value = data }
  // Reading falls back to the reviewed list; only a requested check reports a failure.
  catch { if (alive && check) failed.value = true } finally { if (alive) loading.value = false }
}
onMounted(() => { if (props.mode === 'tower') load() })
const names = computed(() => [...new Set([...props.bosses, ...challengeGuides.filter(guide => guide.modes.includes(props.mode) && guide.boss).map(guide => guide.boss)])].sort((a, b) => a.localeCompare(b, 'zh-CN')))
const found = computed(() => mergeTowerGuides(remote.value?.guides)), guides = computed(() => selectChallengeGuides(props.mode, boss.value === 'all' ? '' : boss.value, now.value, found.value))
const previous = computed(() => props.mode === 'tower' && !guides.value.length ? previousTowerGuides(now.value, found.value) : [])
const groups = computed(() => [{ key: 'current', guides: guides.value }, { key: 'previous', guides: previous.value }].filter(group => group.guides.length))
const checkedAt = computed(() => Number.isFinite(Date.parse(remote.value?.checked_at)) ? timeText(remote.value.checked_at) : challengeGuideUpdatedAt)
</script>
<template>
  <div class="flex flex-col gap-4">
    <div class="flex flex-wrap items-center justify-between gap-2"><p class="text-muted-foreground text-[13px]">核对于 {{ checkedAt }}</p><Button v-if="canCheck" size="sm" variant="outline" :disabled="loading" @click="load(true)"><Spinner v-if="loading" data-icon="inline-start" />{{ loading ? '正在检查' : '检查更新' }}</Button></div>
    <p v-if="mode === 'tower'" class="text-muted-foreground text-[13px]">只列出当期的图文攻略，按原帖标注的周期筛选。自动收录的帖子写明“还没有校对”。</p>
    <Notice v-if="failed || remote?.error">{{ failed ? '检查失败，保留上次的结果，请稍后重试。' : remote.error }}</Notice>
    <p v-else-if="remote?.deferred" role="status" class="text-muted-foreground text-[13px]">距离上次检查不到 30 秒，显示已有的结果。</p>
    <Select v-if="mode === 'hologram'" v-model="boss"><SelectTrigger class="w-full sm:w-64" aria-label="筛选首领"><SelectValue /></SelectTrigger><SelectContent><SelectGroup><SelectItem value="all">全部首领和入门资料</SelectItem><SelectItem v-for="name in names" :key="name" :value="name">{{ name }}</SelectItem></SelectGroup></SelectContent></Select>
    <p v-if="!guides.length" class="text-muted-foreground border-y py-4">{{ mode === 'tower' ? '还没有当期的图文攻略。' : mode === 'hologram' ? '没有这位首领的攻略，可以选“全部首领和入门资料”。' : '还没有这个玩法的攻略。' }}</p>
    <component :is="group.key === 'previous' ? 'details' : 'div'" v-for="group in groups" :key="group.key">
      <summary v-if="group.key === 'previous'" class="cursor-pointer font-medium">上一期的攻略，增益不同，只供参考</summary>
      <ul><li v-for="guide in group.guides" :key="guide.id" class="border-b py-4 first:pt-1">
        <div class="flex items-start gap-3"><GameIcon v-if="guide.boss" :candidates="[namedIcon('echoes', guide.boss)].filter(Boolean)" :name="guide.boss" /><div class="min-w-0 flex-1"><h3 class="font-medium">{{ [guide.boss, guide.scope].filter(Boolean).join('，') }}</h3><p class="text-muted-foreground text-[13px]">{{ [guide.version ? `V${guide.version}` : '版本未确认', guide.format, guide.author, guide.publishedAt && `发布于 ${guide.publishedAt}`].filter(Boolean).join('，') }}<span v-if="guide.status === 'unreviewed'" class="text-foreground font-medium">，还没有校对</span></p></div></div>
        <p class="mt-2">{{ guide.summary }}</p>
        <GuideLineups v-if="(guide.lineupImages || []).some(safeWuwaIcon)" class="mt-3" :guide="guide" />
        <p class="text-muted-foreground mt-2 text-[13px]">原帖标题：{{ guide.title }}<OutLink v-if="guideSourceUrl(guide.url)" :href="guideSourceUrl(guide.url)" class="ml-2">查看原帖</OutLink></p>
      </li></ul>
    </component>
  </div>
</template>
