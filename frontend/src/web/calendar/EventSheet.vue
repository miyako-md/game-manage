<script setup>
import { computed, ref, watch } from 'vue'
import { CheckIcon, StarIcon } from '@lucide/vue'
import { toast } from 'vue-sonner'
import { DAY_MS, browserCalendarBoundary, deadlineLabel, formatBrowserDateTime, isEstimatedEnd, safeUrl } from '../../calendar.js'
import { alarmTime, eventCountdown } from '../../calendar-tools.js'
import { eventArtwork } from '../../event-artwork.js'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Checkbox } from '@/components/ui/checkbox'
import { Field, FieldDescription, FieldLabel } from '@/components/ui/field'
import { Select, SelectContent, SelectGroup, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Sheet, SheetContent, SheetDescription, SheetFooter, SheetHeader, SheetTitle } from '@/components/ui/sheet'
import LineBadge from '@/components/LineBadge.vue'
import Notice from '@/components/Notice.vue'
import OutLink from '@/components/OutLink.vue'
import Picture from '@/components/Picture.vue'
import { useWorkspace } from '@/app/workspace.js'
import DeadlineOverride from './DeadlineOverride.vue'
import { downloadCalendar, withGeometry, zoneName } from './model.js'

const { openedEvent, closeEvent, publicSnapshots, marks, now, isAdmin, loadCalendar } = useWorkspace()
// The last event stays while the sheet slides out.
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
const facts = computed(() => {
  const row = event.value, notes = []
  if (row.end_at && row.end_precision === 'version_end' && !estimated.value && !row.end_basis) notes.push(`${row.end_text}，时刻取自下个版本的维护预告`)
  else if (row.end_at && row.end_text) notes.push(`公告原文：${row.end_text}`)
  return [['开始', browserCalendarBoundary(row, 'start'), row.geometry.approximateStart ? '只公布了日期，具体时刻未知' : ''], ['截止', browserCalendarBoundary(row, 'end'), notes.join()],
    ...(row.participation ? [['参与条件', row.participation]] : []), ...(row.rewards ? [['奖励', row.rewards]] : []),
    ['来源', [row.source_name, row.source_title].filter(Boolean).join(' · ') || '未提供'], ['读取时间', formatBrowserDateTime(row.fetchedAt) === '未知' ? '未提供' : formatBrowserDateTime(row.fetchedAt)]]
})
const source = computed(() => safeUrl(event.value?.source_url))
</script>
<template>
  <Sheet :open="!!openedEvent" @update:open="open => { if (!open) closeEvent() }">
    <SheetContent class="gap-0 data-[side=right]:w-full data-[side=right]:sm:max-w-md">
      <template v-if="event">
        <SheetHeader class="border-b px-5 py-4 pr-12">
          <div class="flex items-center gap-2"><LineBadge :game="event.gameId" /><span class="text-muted-foreground">{{ event.gameName }} · {{ event.category }}</span></div>
          <SheetTitle class="text-xl leading-snug [overflow-wrap:anywhere]">{{ event.name || '未命名活动' }}</SheetTitle>
          <SheetDescription>{{ [event.status, eventCountdown(event, now) || event.geometry.reason].filter(Boolean).join('，') }}</SheetDescription>
        </SheetHeader>
        <div class="flex flex-1 flex-col gap-5 overflow-y-auto overscroll-contain px-5 py-5" :class="'line-' + event.gameId">
          <div v-if="progress != null" class="bg-muted h-1.5 shrink-0 overflow-hidden rounded-[2px]" role="img" :aria-label="`已进行 ${Math.round(progress)}%`"><div class="h-full bg-(--line)" :style="{ width: progress + '%' }" /></div>
          <Picture :candidates="eventArtwork(event, publicSnapshots)" class="aspect-video w-full rounded-md object-cover" />
          <Notice v-if="event.stale">来源暂时没有更新，时间可能已经变化。</Notice>
          <Notice v-if="deadlineLabel(event) || event.end_basis" :title="deadlineLabel(event) || '截止依据'">{{ [event.end_basis, estimated && '可能调整，以官方公告为准'].filter(Boolean).join('。') }}</Notice>
          <dl class="grid grid-cols-[4.5rem_minmax(0,1fr)] gap-y-3"><template v-for="[label, value, note] in facts" :key="label"><dt class="text-muted-foreground">{{ label }}</dt><dd class="[overflow-wrap:anywhere]">{{ value }}<span v-if="note" class="text-muted-foreground block text-[13px]">{{ note }}</span></dd></template></dl>
          <p class="text-muted-foreground text-[13px]">以上为{{ zoneName() }}。<OutLink v-if="source" :href="source">查看公告原文</OutLink></p>
          <p v-if="event.source_note" class="text-muted-foreground text-[13px]">{{ event.source_note }}</p>
          <Field v-if="canRemind">
            <FieldLabel for="event-reminder">截止前提醒<Badge v-if="estimated" variant="outline" class="border-dashed">预计时间</Badge></FieldLabel>
            <label v-if="estimated" class="flex items-start gap-2.5"><Checkbox v-model="accepted" class="mt-0.5" /><span>截止时间是推算的，我接受提醒可能不准</span></label>
            <Select v-model="reminder" :disabled="estimated && !accepted"><SelectTrigger id="event-reminder" class="w-full"><SelectValue /></SelectTrigger><SelectContent><SelectGroup><SelectItem value="none">不提醒</SelectItem><SelectItem v-for="value in hours" :key="value" :value="String(value)">提前 {{ value }} 小时</SelectItem></SelectGroup></SelectContent></Select>
            <FieldDescription>选择后下载日历文件，导入系统日历由它提醒。<Button v-if="reminder !== 'none' && (!estimated || accepted)" variant="link" size="sm" class="h-auto px-0" @click="save">重新下载</Button></FieldDescription>
          </Field>
          <DeadlineOverride v-if="isAdmin" :key="event.event_key" :event="event" @saved="loadCalendar(true)" />
        </div>
        <SheetFooter class="flex-row border-t px-5 py-4">
          <Button class="flex-1" :variant="mark.done ? 'secondary' : 'default'" :aria-pressed="!!mark.done" @click="marks.change(event, { done: !mark.done })"><CheckIcon data-icon="inline-start" />{{ mark.done ? '已完成，点击取消' : '标记完成' }}</Button>
          <Button class="flex-1" variant="outline" :aria-pressed="!!mark.follow" @click="marks.change(event, { follow: !mark.follow })"><StarIcon data-icon="inline-start" :class="mark.follow && 'fill-current'" />{{ mark.follow ? '已关注' : '关注' }}</Button>
        </SheetFooter>
      </template>
    </SheetContent>
  </Sheet>
</template>
