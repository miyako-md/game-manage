<script setup>
import { onBeforeUnmount, ref } from 'vue'
import { displayBeijing } from '../../time.js'
import { Button } from '@/components/ui/button'
import { Checkbox } from '@/components/ui/checkbox'
import { Field, FieldLabel } from '@/components/ui/field'
import { Input } from '@/components/ui/input'

/** Reminders for the saved goals of this character, on the site and as a private QQ message, set apart. */
const props = defineProps({ api: { type: Object, required: true } })
const site = ref(null), messages = ref([]), quiet = ref(''), siteBusy = ref(false), siteNote = ref(''), siteError = ref('')
const qq = ref(null), qqBusy = ref(false), qqNote = ref(''), qqError = ref('')
let storedQq, disposed = false
onBeforeUnmount(() => { disposed = true })
const hoursValid = value => Number.isInteger(value) && value >= 1 && value <= 168
async function useSite(save) {
  if (siteBusy.value) return
  siteError.value = siteNote.value = ''
  if (save && site.value.enabled && !hoursValid(site.value.hours)) { siteError.value = '提前时间请填 1 至 168 的整数。'; return }
  siteBusy.value = true
  try {
    const { rule } = save ? await props.api.save(site.value.enabled ? site.value.hours : null) : await props.api.rule()
    if (disposed) return
    site.value = { enabled: rule.draw_deadline_hours != null, hours: rule.draw_deadline_hours ?? 24 }
    quiet.value = rule.quiet_start ? `${rule.quiet_start} 至 ${rule.quiet_end}` : ''
    if (save) siteNote.value = site.value.enabled ? '已开启站内提醒。' : '已关闭站内提醒。'
    try { messages.value = (await props.api.inbox()).messages.filter(row => row.title === '卡池即将截止') } catch { siteError.value = '收件箱暂时不可用，请稍后刷新。' }
  } catch { siteError.value = save ? '没有确认提醒设置，请刷新核对。' : '无法读取提醒设置，请稍后重试。' } finally { siteBusy.value = false }
}
async function useQq(save) {
  if (qqBusy.value) return
  qqError.value = qqNote.value = ''
  const draft = qq.value
  if (save && draft.enabled) {
    if (!draft.bound) return
    if (!hoursValid(draft.hours)) { qqError.value = '提前时间请填 1 至 168 的整数。'; return }
    if (!draft.quiet_start || !draft.quiet_end) { qqError.value = '请填写静默的开始和结束时间。'; return }
  }
  qqBusy.value = true
  try {
    // Turning it off has to work even after an incomplete edit.
    const answer = save ? await props.api.saveQq(draft.enabled ? draft : { ...storedQq, enabled: false }) : await props.api.qqRule()
    if (disposed) return
    storedQq = { ...answer }; qq.value = { ...answer }
    if (save) qqNote.value = answer.enabled ? '已开启 QQ 私聊提醒。' : '已关闭 QQ 私聊提醒。'
  } catch { qqError.value = save ? '没有确认 QQ 提醒设置，请刷新核对绑定和设置。' : '无法读取 QQ 提醒设置，请稍后重试。' } finally { qqBusy.value = false }
}
const refresh = () => { useSite(); useQq() }
function toggle(event) { if (event.target.open) { if (!site.value) useSite(); if (!qq.value) useQq() } }
const number = value => value === '' ? NaN : Number(value)
</script>
<template>
  <details class="border-t pt-3" @toggle="toggle"><summary class="cursor-pointer font-medium">卡池截止提醒</summary>
    <p class="text-muted-foreground mt-2 max-w-prose text-[13px]">只提醒当前角色已保存的目标。站内和 QQ 私聊分别设置，每个目标在每个渠道最多提醒一次，不会发到群里。</p>
    <div class="mt-3 grid items-start gap-x-10 gap-y-6 lg:grid-cols-2">
      <form v-if="site" class="flex flex-col gap-3" @submit.prevent="useSite(true)"><h4 class="font-medium">站内提醒</h4>
        <label class="flex items-center gap-2"><Checkbox v-model="site.enabled" :disabled="siteBusy" />开启</label>
        <Field><FieldLabel for="remind-hours">提前几小时</FieldLabel><Input id="remind-hours" type="number" inputmode="numeric" min="1" max="168" :disabled="siteBusy || !site.enabled" :model-value="Number.isNaN(site.hours) ? '' : site.hours" @update:model-value="value => site.hours = number(value)" /></Field>
        <p v-if="quiet" class="text-muted-foreground text-[13px]">静默时段为北京时间 {{ quiet }}，结束时已经过期的目标不补发。</p>
        <Button type="submit" size="sm" class="self-start" :disabled="siteBusy">保存站内提醒</Button><p role="status" :class="siteError && 'text-destructive'">{{ siteError || siteNote }}</p>
      </form>
      <p v-else role="status" :class="siteError && 'text-destructive'">{{ siteError || '正在读取站内提醒' }}</p>
      <form v-if="qq" class="flex flex-col gap-3" @submit.prevent="useQq(true)"><h4 class="font-medium">QQ 私聊提醒</h4>
        <p v-if="!qq.bound">还没有可用的 QQ 绑定，请先到<a href="#/accounts" class="underline underline-offset-4">账号页</a>绑定。</p>
        <label class="flex items-center gap-2"><Checkbox v-model="qq.enabled" :disabled="qqBusy || (!qq.bound && !qq.enabled)" />开启</label>
        <div class="grid gap-3 sm:grid-cols-3"><Field><FieldLabel for="qq-hours">提前几小时</FieldLabel><Input id="qq-hours" type="number" inputmode="numeric" min="1" max="168" :disabled="qqBusy || !qq.enabled" :model-value="Number.isNaN(qq.hours) ? '' : qq.hours" @update:model-value="value => qq.hours = number(value)" /></Field><Field><FieldLabel for="qq-from">静默开始</FieldLabel><Input id="qq-from" v-model="qq.quiet_start" type="time" :disabled="qqBusy || !qq.enabled" /></Field><Field><FieldLabel for="qq-to">静默结束</FieldLabel><Input id="qq-to" v-model="qq.quiet_end" type="time" :disabled="qqBusy || !qq.enabled" /></Field></div>
        <p class="text-muted-foreground text-[13px]">请确认能收到机器人的私聊。静默按北京时间，可以跨午夜，开始和结束相同表示不静默。</p>
        <Button type="submit" size="sm" class="self-start" :disabled="qqBusy || (!qq.bound && !qq.enabled)">保存 QQ 提醒</Button><p role="status" :class="qqError && 'text-destructive'">{{ qqError || qqNote }}</p>
      </form>
      <p v-else role="status" :class="qqError && 'text-destructive'">{{ qqError || '正在读取 QQ 提醒' }}</p>
    </div>
    <div class="mt-4 flex items-center justify-between gap-2"><h4 class="font-medium">最近的站内提醒</h4><Button size="sm" variant="ghost" :disabled="siteBusy || qqBusy" @click="refresh">刷新</Button></div>
    <ul><li v-for="row in messages" :key="row.id" class="border-b py-2"><p>{{ row.body }}</p><p class="text-muted-foreground text-[13px]">{{ displayBeijing(row.delivered_at) }}</p></li></ul>
    <p v-if="site && !messages.length" class="text-muted-foreground">还没有提醒。</p>
  </details>
</template>
