<script setup>
import { ref, watch } from 'vue'
import { toast } from 'vue-sonner'
import { Button } from '@/components/ui/button'
import { Checkbox } from '@/components/ui/checkbox'
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from '@/components/ui/dialog'
import { Field, FieldDescription, FieldGroup, FieldLabel } from '@/components/ui/field'
import { Input } from '@/components/ui/input'
import { ToggleGroup, ToggleGroupItem } from '@/components/ui/toggle-group'
import { useWorkspace } from '@/app/workspace.js'

const open = defineModel('open', { type: Boolean })
const { planner } = useWorkspace()
const name = ref(''), daily = ref(true), priority = ref(false)
watch(open, shown => { if (shown) { name.value = ''; daily.value = true; priority.value = false } })
function add() {
  if (!name.value.trim()) return
  if (planner.addTask({ name: name.value, daily: daily.value, priority: priority.value })) open.value = false
  else toast.error('最多 30 项待办，请先删除旧的。')
}
</script>
<template>
  <Dialog v-model:open="open"><DialogContent>
    <DialogHeader><DialogTitle>添加待办</DialogTitle><DialogDescription>只保存在这个浏览器中，不会同步到其他设备。</DialogDescription></DialogHeader>
    <form id="add-task" @submit.prevent="add"><FieldGroup>
      <Field><FieldLabel for="task-name">内容</FieldLabel><Input id="task-name" v-model="name" maxlength="48" placeholder="例如：兑换每周奖励" autocomplete="off" class="text-base" /></Field>
      <Field><FieldLabel id="task-cycle">重复</FieldLabel><ToggleGroup :model-value="daily ? 'daily' : 'weekly'" type="single" variant="outline" aria-labelledby="task-cycle" @update:model-value="value => { if (value) daily = value === 'daily' }"><ToggleGroupItem value="daily" class="px-4">每日</ToggleGroupItem><ToggleGroupItem value="weekly" class="px-4">每周</ToggleGroupItem></ToggleGroup><FieldDescription>北京时间{{ daily ? '每天' : '每周一' }} 04:00 重置</FieldDescription></Field>
      <label class="flex min-h-8 items-center gap-2.5"><Checkbox v-model="priority" />优先，排在同一时段的最前面</label>
    </FieldGroup></form>
    <DialogFooter><Button variant="outline" @click="open = false">取消</Button><Button type="submit" form="add-task" :disabled="!name.trim() || planner.isFull()">{{ planner.isFull() ? '已满 30 项' : '添加' }}</Button></DialogFooter>
  </DialogContent></Dialog>
</template>
