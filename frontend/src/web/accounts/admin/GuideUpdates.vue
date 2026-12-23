<script setup>
import { computed, ref } from 'vue'
import { checkCloudGuides, extractCloudGuide, getCloudGuideStatus } from '../../../cloud-guides-api.js'
import { formatTime } from '../../../dashboard.js'
import { safeGuideUrl } from '../../../nte-guides-api.js'
import { guideSourceUrl } from '../../../wuwa-guides.js'
import { Button } from '@/components/ui/button'
import OutLink from '@/components/OutLink.vue'
import { useWorkspace } from '@/app/workspace.js'
import SettingRow from '../SettingRow.vue'
import MoreButton from './MoreButton.vue'
import { useJobWatch } from './watch-job.js'

/** What the daily check of the public guide sources found, and what still needs a person. */
const STATES = { idle: '空闲', queued: '已排队', running: '正在检查' }, OUTCOMES = { ok: '完成', partial: '部分完成', stopped: '已停止', failed: '失败' }
const PENDING = [['not_extracted', '新帖还没有提炼', '本轮名额已用完或还没轮到，可以立即提炼。'], ['extracted_empty', '提炼过，但没有识别到内容', '原帖的内容在图片里，线上不能识别图片，需要对照原图人工整理。'], ['awaiting_review', '提炼完成，等待人工核对', '这个角色已有核对过的攻略，核对新内容之后才会替换。']]
const GALLERY = /^https:\/\/gachage\.win\/zh\/(wuwa|endfield)\/characters\/[a-z0-9-]+\/$/
const { now } = useWorkspace()
const open = ref(false), cooldownUntil = ref(0), extracting = ref(''), active = value => ['queued', 'running'].includes(value?.job?.state)
const cool = seconds => { if (seconds > 0) cooldownUntil.value = Date.now() + seconds * 1000 }
const { status, error, message, busy, paused, check, act } = useJobWatch({
  failure: '无法读取攻略更新状态，请手动检查。', running: active, read: getCloudGuideStatus,
  received(value, before) {
    if (active(before) && !active(value)) message.value = value.job.last_run?.outcome === 'ok' ? '检查已完成。' : '检查已结束，请看结果和失败的项目。'
    cool(value.job.retry_after)
  },
})
const cooling = computed(() => cooldownUntil.value > now.value), job = computed(() => status.value?.job || {}), wuwa = computed(() => status.value?.wuthering_waves || {}), nte = computed(() => status.value?.nte || {}), tower = computed(() => status.value?.tower || {})
const groups = computed(() => PENDING.map(([state, title, note]) => ({ state, title, note, items: (wuwa.value.pending || []).filter(item => (item.state || 'not_extracted') === state) })).filter(group => group.items.length))
const time = value => value ? formatTime(value) : '未知', count = value => Number.isInteger(value) ? value : '未知'
// What still needs a person, over all three games; the row says it before it is opened.
const waiting = computed(() => (wuwa.value.pending?.length || 0) + (wuwa.value.failed?.length || 0) + (nte.value.new_posts?.length || 0) + Object.values(status.value?.discovery || {}).reduce((sum, data) => sum + data.new_posts.length, 0))
const summary = computed(() => status.value ? `鸣潮角色攻略：已检查 ${count(wuwa.value.roles_checked)} / ${count(wuwa.value.roles_total)} 名。${waiting.value ? `${waiting.value} 项等你处理` : '没有等你处理的内容'}，后台任务${STATES[job.value.state] || '状态未知'}。` : '正在读取攻略更新状态')
const checkNow = () => active(status.value) || cooling.value || act(async (signal, current) => {
  const result = await checkCloudGuides(signal)
  if (!current()) return
  cool(result.retry_after); await check()
  message.value = result.state === 'merged' ? '已有检查在进行，这次请求已合并。' : '已排入后台检查。'
}, problem => { if (problem.status === 429) cool(problem.retryAfter); return problem.message || '无法提交检查，请稍后重试。' })
async function extract(item) {
  extracting.value = String(item.character_id)
  await act(async (signal, current) => { await extractCloudGuide(item, signal); if (current()) { await check(); message.value = `已提炼${item.name}的新帖，结果在该角色的攻略里。` } }, problem => problem.message || '提炼失败，请稍后重试。')
  extracting.value = ''
}
</script>
<template>
  <SettingRow name="攻略更新" :note="error || summary" :warn="!!error">
    <Button size="sm" variant="outline" :disabled="busy || active(status) || cooling || !status" @click="checkNow">{{ active(status) ? '正在检查' : '立即检查' }}</Button><Button size="sm" variant="ghost" :disabled="busy" @click="check">刷新状态</Button><MoreButton v-if="status" v-model="open" of="攻略更新" />
    <template v-if="open || message || paused || cooling && !active(status)" #more>
    <p v-if="message" role="status" class="pb-1">{{ message }}</p><p v-if="cooling && !active(status)" class="text-muted-foreground pb-1 text-[13px]">{{ formatTime(cooldownUntil) }} 之后可以再次检查。</p><p v-if="paused && !error" class="text-muted-foreground pb-1 text-[13px]">已停止自动刷新，点“刷新状态”继续。</p>
    <template v-if="open"><p class="text-muted-foreground pb-1 text-[13px]">每天检查三款游戏的公开攻略来源。新发现的条目和自动提炼的内容都需要人工核对。</p>
    <ul v-if="status" class="mt-1 grid gap-x-10 lg:grid-cols-2">
      <li class="border-t py-3"><p class="font-medium">后台任务：{{ STATES[job.state] || '状态未知' }}</p><p class="text-muted-foreground text-[13px]">{{ job.last_run ? [`最近 ${time(job.last_run.started_at)}`, OUTCOMES[job.last_run.outcome] || '结果未知', job.last_run.stop_code && `停止原因 ${job.last_run.stop_code}`].filter(Boolean).join('，') : '还没有运行过' }}。下次 {{ time(job.next_run_at) }}</p></li>
      <li class="border-t py-3"><p class="font-medium">逆境深塔：{{ { true: '当期已收录', false: '当期还没有收录' }[tower.current_period_covered] || '收录情况未知' }}</p><p class="text-muted-foreground text-[13px]">最近检查 {{ time(tower.checked_at) }}{{ tower.error_code ? `，失败 ${tower.error_code}` : '' }}</p></li>
      <li class="border-t py-3 lg:col-span-2"><p class="font-medium">鸣潮角色攻略：已检查 {{ count(wuwa.roles_checked) }} / {{ count(wuwa.roles_total) }} 名</p><p class="text-muted-foreground text-[13px]">最早一次检查 {{ time(wuwa.checked_at_oldest) }}{{ Array.isArray(wuwa.pending) && !wuwa.pending.length ? '，没有待处理的新帖' : '' }}</p>
        <details v-for="group in groups" :key="group.state" open class="mt-2"><summary class="cursor-pointer">{{ group.title }}（{{ group.items.length }}）</summary><p class="text-muted-foreground text-[13px]">{{ group.note }}</p><ul><li v-for="item in group.items" :key="item.character_id" class="flex flex-wrap items-center gap-x-3 gap-y-1 py-1.5"><span class="min-w-0 flex-1 [overflow-wrap:anywhere]"><b class="font-medium">{{ item.name }}</b> {{ item.title }}<span class="text-muted-foreground block text-[13px]">{{ item.author }}，{{ time(item.published_at) }}</span></span><OutLink v-if="guideSourceUrl(item.url)" :href="guideSourceUrl(item.url)">原帖</OutLink><Button v-if="group.state === 'not_extracted' && item.kind !== 'video'" size="sm" variant="outline" :disabled="busy || active(status)" @click="extract(item)">{{ extracting === String(item.character_id) ? '正在提炼' : '立即提炼' }}</Button></li></ul></details>
        <details v-if="wuwa.extraction_failed?.length" class="mt-2"><summary class="cursor-pointer">提炼失败（{{ wuwa.extraction_failed.length }}）</summary><p>{{ wuwa.extraction_failed.map(item => item.name).join('、') }}</p></details>
        <details v-if="wuwa.failed?.length" class="mt-2"><summary class="cursor-pointer">检查失败（{{ wuwa.failed.length }}）</summary><p>{{ wuwa.failed.map(item => `${item.name}（${item.error_code || '原因未知'}）`).join('、') }}</p></details></li>
      <li v-for="(data, game) in status.discovery" :key="game" class="border-t py-3"><p class="font-medium">{{ game === 'wuwa' ? '鸣潮' : '终末地' }}图鉴：{{ data.new_posts.length }} 篇待核对</p><p class="text-muted-foreground text-[13px]">最近成功 {{ time(data.checked_at) }}</p><ul><li v-for="item in data.new_posts" :key="item.url" class="py-1"><OutLink v-if="GALLERY.test(item.url)" :href="item.url">{{ item.title }}</OutLink><template v-else>{{ item.title }}</template></li></ul></li>
      <li class="border-t py-3 lg:col-span-2"><p class="font-medium">异环攻略：{{ nte.new_posts?.length ? `${nte.new_posts.length} 篇新帖待收录` : nte.author_checked_at ? '没有待收录的新帖' : '还没有检查作者的新帖' }}</p><p class="text-muted-foreground text-[13px]">最近检查 {{ time(nte.author_checked_at) }}</p>
        <ul><li v-for="post in nte.new_posts || []" :key="post.id" class="py-1"><b class="font-medium">{{ post.role || '全角色' }}</b> <OutLink v-if="safeGuideUrl(post.url)" :href="safeGuideUrl(post.url)">{{ post.title }}</OutLink><template v-else>{{ post.title }}</template><span class="text-muted-foreground text-[13px]">，{{ time(post.published_at) }}{{ !post.role ? '' : post.known_role ? '，攻略页提示有新版本' : '，攻略页先显示原图' }}</span></li></ul>
        <details v-if="nte.posts?.length" class="mt-1"><summary class="cursor-pointer">已收录的原帖（{{ nte.posts.length }}）</summary><p v-for="post in nte.posts" :key="post.post_id" class="py-1">{{ post.title }}<span class="text-muted-foreground text-[13px]"> 读取于 {{ time(post.fetched_at) }}{{ post.summary_changed ? '，原帖有更新，摘要待核对' : '' }}{{ post.error ? '，最近读取失败' : post.stale ? '，待更新' : '' }}</span></p></details></li>
    </ul>
    </template></template>
  </SettingRow>
</template>
