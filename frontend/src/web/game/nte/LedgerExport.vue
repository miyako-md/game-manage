<script setup>
import { onBeforeUnmount, ref, watch } from 'vue'
import { exportLedger } from '../../../nte-gacha-api.js'
import { Button } from '@/components/ui/button'
import { Checkbox } from '@/components/ui/checkbox'
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from '@/components/ui/dialog'
import { Field, FieldDescription, FieldLabel } from '@/components/ui/field'
import { Input } from '@/components/ui/input'
import { useGame } from '../use-game.js'
import Choice from './Choice.vue'

/** Saves the ledger as a file that can be imported again, whole or in parts of up to 2,000 records. */
defineProps({ choices: { type: Array, required: true } })
const open = defineModel('open', { type: Boolean })
const { role } = useGame()
const pool = ref(''), parts = ref(false), start = ref(1), next = ref(null), busy = ref(false), error = ref(''), message = ref('')
let ticket = 0
onBeforeUnmount(() => { ticket++ })
watch([pool, parts], () => { start.value = 1; next.value = null; error.value = message.value = '' })
async function save(from) {
  if (busy.value) return
  const mine = ++ticket, offset = Math.max(0, Math.floor(Number(from) || 1) - 1)
  start.value = offset + 1; busy.value = true; error.value = message.value = ''
  try {
    const data = await exportLedger(pool.value, parts.value ? offset : null)
    if (mine !== ticket) return
    const link = document.createElement('a')
    link.href = URL.createObjectURL(new Blob([JSON.stringify(data)], { type: 'application/json' }))
    link.download = `nte-gacha-${role.value}${parts.value ? `-from-${offset + 1}` : ''}.json`
    link.click(); setTimeout(() => URL.revokeObjectURL(link.href), 1000)
    next.value = parts.value ? data.export_page?.next_offset ?? null : null
    message.value = `已导出 ${data.records?.length ?? 0} 条。${!parts.value ? '' : next.value == null ? '已经到末尾。' : `下一段从第 ${next.value + 1} 条开始。`}`
  } catch (failure) { if (mine === ticket && failure.name !== 'AbortError') error.value = failure.message }
  finally { if (mine === ticket) busy.value = false }
}
</script>
<template>
  <Dialog v-model:open="open"><DialogContent>
    <DialogHeader><DialogTitle>导出逐抽记录</DialogTitle><DialogDescription>导出的 JSON 可以作为备份，以后再导入这个账本。</DialogDescription></DialogHeader>
    <Field><FieldLabel for="export-pool">卡池</FieldLabel><Choice id="export-pool" v-model="pool" label="导出的卡池" size="default" wide :options="choices" :disabled="busy" /></Field>
    <label class="flex items-center gap-2"><Checkbox v-model="parts" :disabled="busy" />分段导出，适合很大的账本</label>
    <Field v-if="parts"><FieldLabel for="export-start">从第几条开始</FieldLabel><Input id="export-start" v-model="start" type="number" min="1" inputmode="numeric" :disabled="busy" /><FieldDescription>每段最多 2,000 条。请下载全部分段，期间不要导入新记录。恢复后要重新确认记录连续，才能计算垫抽。</FieldDescription></Field>
    <p v-if="error || message" role="status" :class="error && 'text-destructive'">{{ error || message }}</p>
    <DialogFooter><Button variant="outline" @click="open = false">关闭</Button><Button v-if="next != null" :disabled="busy" @click="save(next + 1)">导出下一段</Button><Button v-else :disabled="busy" @click="save(start)">{{ busy ? '正在导出' : '导出' }}</Button></DialogFooter>
  </DialogContent></Dialog>
</template>
