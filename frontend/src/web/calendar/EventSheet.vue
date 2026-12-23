<script setup>
import { computed, ref, watch } from 'vue'
import { CheckIcon, StarIcon, XIcon } from '@lucide/vue'
import { toast } from 'vue-sonner'
import { DAY_MS, browserCalendarBoundary, deadlineLabel, formatBrowserDateTime, isEstimatedEnd, safeUrl } from '../../calendar.js'
import { alarmTime, eventCountdown } from '../../calendar-tools.js'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Checkbox } from '@/components/ui/checkbox'
import { Dialog, DialogClose, DialogContent, DialogDescription, DialogTitle } from '@/components/ui/dialog'
import { Field, FieldDescription, FieldLabel } from '@/components/ui/field'
import { Select, SelectContent, SelectGroup, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import LineBadge from '@/components/LineBadge.vue'
import Meter from '@/components/Meter.vue'
import Notice from '@/components/Notice.vue'
import OutLink from '@/components/OutLink.vue'
import Picture from '@/components/Picture.vue'
import { eventPictures } from '@/app/art.js'
import { useWorkspace } from '@/app/workspace.js'
import DeadlineOverride from './DeadlineOverride.vue'
import { downloadCalendar, kindOf, timeLeft, withGeometry, zoneName } from './model.js'

const { openedEvent, closeEvent, publicSnapshots, marks, now, isAdmin, loadCalendar } = useWorkspace()
// The last event stays while the panel fades out.
const last = ref(null)
watch(openedEvent, event => { if (event) last.value = event }, { immediate: true })
const event = computed(() => last.value && withGeometry(openedEvent.value || last.value, { start: now.value, end: now.value + DAY_MS }, now.value))
const mark = computed(() => event.value ? marks.markOf(event.value) : {})
const estimated = computed(() => isEstimatedEnd(event.value)), accepted = ref(false)
watch(() => [event.value?.key, event.value?.end_at, event.value?.end_basis].join(), () => { accepted.value = false })
const progress = computed(() => { const { start, end, permanent } = event.value.geometry; return start == null || end == null || permanent || estimated.value || start > now.value ? null : Math.min(100, (now.value - start) / (end - start) * 100) })
const hours = computed(() => [72, 24, 3, 1].filter(value => alarmTime(event.value, value) > now.value))
const canRemind = computed(() => !event.value.stale && event.value.geometry.kind !== 'invalid' && !mark.value.done && hours.value.length > 0)
const reminder = computed({
  get: () => hours.value.includes(mark.value.hours) ? String(mark.value.hours) : 'none',
  set(value) {
    if (estimated.value && !accepted.value) return
    const chosen = value === 'none' ? 0 : Number(value)
    marks.change(event.value, { hours: chosen, estimateAccepted: null })
    if (chosen) save()
  },
})
function save() {
  // The file carries no alarm unless the consent names the estimate it is made for, which may have moved since.
  if (estimated.value) marks.change(event.value, { estimateAccepted: event.value.end_at })
  downloadCalendar([event.value], marks.all.value)
  toast.success('提醒文件已下载', { description: '导入系统日历后生效。修改或取消已导入的提醒，请在系统日历中操作。' })
}
// The three figures at the top: when it starts, when it ends, and what is left. Without a published time there is nothing to count.
const figures = computed(() => {
  const row = event.value, notes = [], [label, ...left] = eventCountdown(row, now.value).split(' ')
  if (row.end_at && row.end_precision === 'version_end' && !estimated.value && !row.end_basis) notes.push(`${row.end_text}，时刻取自下个版本的维护预告`)
  else if (row.end_at && row.end_text) notes.push(`公告原文：${row.end_text}`)
  return [['开始', boundary(row, 'start'), row.geometry.approximateStart ? '只公布了日期，具体时刻未知' : ''], ['截止', boundary(row, 'end'), notes.join()], left.length ? [{ 距截止: '还剩', 距预计截止: '预计还剩' }[label] || label, left.join(' ')] : ['状态', timeLeft(row, now.value)]]
})
// The label under the title already says how the deadline is known.
const boundary = (row, side) => browserCalendarBoundary(row, side).split(' · ').filter(part => part !== deadlineLabel(row)).join('，')
  .replace(/(\d{4})-(\d\d)-(\d\d)/, (_, year, month, day) => `${Number(year) === new Date(now.value).getFullYear() ? '' : `${year} 年 `}${Number(month)} 月 ${Number(day)} 日`)
const facts = computed(() => { const row = event.value; return [['参与条件', row.participation], ['奖励', row.rewards]].filter(([, value]) => value) })
const origin = computed(() => { const row = event.value, read = formatBrowserDateTime(row.fetchedAt); return `来源：${[row.source_name, row.source_title].filter(Boolean).join('，') || '未提供'}。${read === '未知' ? '' : `读取于 ${read}。`}以上为${zoneName()}。` })
const source = computed(() => safeUrl(event.value?.source_url))
</script>
<template>
  <Dialog :open="!!openedEvent" @update:open="open => { if (!open) closeEvent() }">
    <DialogContent :show-close-button="false" class="bg-card flex max-h-[calc(100dvh-2rem)] flex-col gap-0 overflow-hidden p-0 text-[15px] shadow-2xl sm:max-w-[53.75rem]">
      <div v-if="event" class="min-h-0 flex-1 overflow-y-auto overscroll-contain" :class="'line-' + event.gameId">
        <div class="bg-muted relative aspect-21/10 max-h-[40dvh] w-full overflow-hidden"><Picture :candidates="eventPictures(event, publicSnapshots)" class="size-full object-cover object-[50%_25%]" eager /><Meter v-if="progress != null" class="absolute inset-x-0 bottom-0 h-1 rounded-none" :value="Math.round(progress)" :max="100" :game="event.gameId" label="已经过去的时间" /></div>
        <div class="flex flex-col gap-3 px-4.5 pt-4.5 pb-6 md:px-7 md:pt-5.5 md:pb-7">
          <p class="text-muted-foreground flex items-center gap-2 text-sm"><LineBadge :game="event.gameId" />{{ event.gameName }}，{{ kindOf(event) }}</p>
          <DialogTitle class="title text-[1.375rem] leading-[1.28] [overflow-wrap:anywhere] md:text-[1.75rem]">{{ event.name || '未命名活动' }}</DialogTitle>
          <DialogDescription class="sr-only">{{ [event.status, eventCountdown(event, now) || event.geometry.reason].filter(Boolean).join('，') }}</DialogDescription>
          <dl class="flex flex-wrap gap-x-10 gap-y-3 border-y py-3.5"><div v-for="[label, value, note] in figures" :key="label" class="max-w-full"><dt class="text-muted-foreground text-[13px]">{{ label }}</dt><dd class="mt-0.5 text-[17px] font-bold [overflow-wrap:anywhere]">{{ value }}<span v-if="note" class="text-muted-foreground block text-[13px] font-normal">{{ note }}</span></dd></div></dl>
          <Notice v-if="event.stale">来源暂时没有更新，时间可能已经变化。</Notice>
          <p v-if="deadlineLabel(event) || event.end_basis"><b class="font-semibold">{{ deadlineLabel(event) || '截止依据' }}</b><span class="text-muted-foreground block">{{ [event.end_basis, estimated && '可能调整，以官方公告为准'].filter(Boolean).join('。') }}</span></p>
          <dl v-if="facts.length" class="grid grid-cols-[4.5rem_minmax(0,1fr)] gap-y-2"><template v-for="[label, value] in facts" :key="label"><dt class="text-muted-foreground">{{ label }}</dt><dd class="[overflow-wrap:anywhere]">{{ value }}</dd></template></dl>
          <p class="text-muted-foreground text-[13.5px] [overflow-wrap:anywhere]">{{ origin }}<OutLink v-if="source" :href="source">查看公告原文</OutLink></p>
          <p v-if="event.source_note" class="text-muted-foreground text-[13.5px]">{{ event.source_note }}</p>
          <Field v-if="canRemind" class="border-t pt-4 md:max-w-md md:border-t-0 md:pt-1">
            <FieldLabel for="event-reminder">截止前提醒<Badge v-if="estimated" variant="outline" class="border-dashed">预计时间</Badge></FieldLabel>
            <label v-if="estimated" class="flex items-start gap-2.5"><Checkbox v-model="accepted" class="mt-0.5" /><span>截止时间是推算的，我接受提醒可能不准</span></label>
            <Select v-model="reminder" :disabled="estimated && !accepted"><SelectTrigger id="event-reminder" class="w-full"><SelectValue /></SelectTrigger><SelectContent><SelectGroup><SelectItem value="none">不提醒</SelectItem><SelectItem v-for="value in hours" :key="value" :value="String(value)">提前 {{ value }} 小时</SelectItem></SelectGroup></SelectContent></Select>
            <FieldDescription>选择后下载日历文件，导入系统日历由它提醒。<Button v-if="reminder !== 'none' && (!estimated || accepted)" variant="link" size="sm" class="h-auto px-0" @click="save">重新下载</Button></FieldDescription>
          </Field>
          <DeadlineOverride v-if="isAdmin" :key="event.event_key" :event="event" @saved="loadCalendar(true)" />
        </div>
      </div>
      <div v-if="event" class="flex gap-2.5 border-t px-4.5 py-3.5 md:justify-end md:px-7">
        <Button class="max-md:flex-1" variant="outline" :aria-pressed="!!mark.follow" @click="marks.change(event, { follow: !mark.follow })"><StarIcon data-icon="inline-start" :class="mark.follow && 'fill-current'" />{{ mark.follow ? '已关注' : '关注' }}</Button>
        <Button class="max-md:flex-1" :variant="mark.done ? 'secondary' : 'default'" :aria-pressed="!!mark.done" @click="marks.change(event, { done: !mark.done })"><CheckIcon data-icon="inline-start" />{{ mark.done ? '已完成，点击取消' : '标记完成' }}</Button>
      </div>
      <DialogClose as-child><Button variant="ghost" size="icon" aria-label="关闭" class="on-art absolute top-3.5 right-3.5 border-white/15 bg-black/70 hover:bg-black dark:hover:bg-black"><XIcon /></Button></DialogClose>
    </DialogContent>
  </Dialog>
</template>
