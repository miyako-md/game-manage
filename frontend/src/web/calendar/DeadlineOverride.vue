<script setup>
import { computed, onBeforeUnmount, ref, watch } from 'vue'
import { DAY_MS, parseBeijingTime } from '../../calendar.js'
import { requestJson } from '../../http-client.js'
import { Button } from '@/components/ui/button'
import { Field, FieldDescription, FieldError, FieldLabel } from '@/components/ui/field'
import { Input } from '@/components/ui/input'
import { confirm } from '@/app/confirm.js'
import { beijingInput } from '@/app/format.js'

/** Administrators correct the deadline that every user sees. */
const props = defineProps({ event: { type: Object, required: true } })
const emit = defineEmits(['saved'])
const start = computed(() => parseBeijingTime(props.event.start_at || props.event.start_date))
const editable = computed(() => props.event.event_key && !props.event.permanent && props.event.end_precision !== 'permanent' && start.value != null)
const end = ref(''), busy = ref(false), error = ref(''), status = ref('')
let revision = 0
watch(() => props.event.end_at, value => { revision++; busy.value = false; error.value = ''; end.value = beijingInput(parseBeijingTime(value)) }, { immediate: true })
onBeforeUnmount(() => { revision++ })
async function save(reset) {
  const { gameId, event_key, name } = props.event, end_at = reset ? null : end.value + ':00+08:00', finish = parseBeijingTime(end_at)
  error.value = status.value = ''
  if (!reset) {
    if (finish == null) { error.value = '请填写有效的北京时间。'; return }
    if (finish <= start.value) { error.value = '截止时间须晚于活动开始时间。'; return }
    if (finish - start.value > 366 * DAY_MS) { error.value = '截止时间须在活动开始后 366 天内。'; return }
  }
  if (!await confirm({ title: reset ? '恢复自动截止时间？' : '修改公共截止时间？', text: `所有用户看到的“${name}”都会改变，请先核对官方公告。`, action: reset ? '恢复自动时间' : '保存公共时间' })) return
  const current = revision
  busy.value = true
  try {
    const answer = await requestJson('/api/admin/calendar-override', { method: 'POST', body: { game: gameId, event_key, end_at }, timeoutMs: 15000 })
    if (current !== revision) return
    if (answer?.ok !== true) throw new Error()
    status.value = reset ? '已恢复自动时间。' : '已保存公共截止时间。'
    emit('saved')
  } catch (failure) {
    if (current !== revision || failure.name === 'AbortError') return
    error.value = failure.status === 403 ? '管理员权限或会话已失效。' : [404, 409].includes(failure.status) ? '活动已经变化，请更新显示后再试。' : failure.status === 422 ? '请检查活动与截止时间。' : '没有确认保存结果，请先更新显示核对。'
  } finally { if (current === revision) busy.value = false }
}
</script>
<template>
  <details v-if="editable" class="border-t pt-3"><summary class="cursor-pointer font-medium">修正截止时间（管理员）</summary>
    <form class="mt-3 flex flex-col gap-3" @submit.prevent="save(false)">
      <Field :data-invalid="!!error || undefined"><FieldLabel for="override-end">截止时间，北京时间</FieldLabel><Input id="override-end" v-model="end" type="datetime-local" required :disabled="busy" :aria-invalid="!!error" /><FieldDescription>会修改所有用户看到的公共日历。</FieldDescription><FieldError v-if="error">{{ error }}</FieldError></Field>
      <div class="flex flex-wrap gap-2"><Button type="submit" size="sm" :disabled="busy || !end">保存公共时间</Button><Button v-if="event.end_precision === 'manual'" type="button" size="sm" variant="outline" :disabled="busy" @click="save(true)">恢复自动时间</Button></div>
      <p v-if="status" role="status">{{ status }}</p>
    </form>
  </details>
</template>
