<script setup>
import { computed, onBeforeUnmount, ref, watch } from 'vue'
import { poolLabel, saveLedgerRule } from '../../../nte-gacha-api.js'
import { Button } from '@/components/ui/button'
import { Checkbox } from '@/components/ui/checkbox'
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from '@/components/ui/dialog'
import { Field, FieldGroup, FieldLabel } from '@/components/ui/field'
import { Input } from '@/components/ui/input'
import { resetReward } from './model.js'

/** The S limit of one pool, as the reader checked it in the game. The site ships no rule of its own for the ledger. */
const props = defineProps({ pool: { type: String, default: '' }, rules: { type: Array, required: true } })
const emit = defineEmits(['close', 'saved'])
const shown = ref(''), limit = ref(''), note = ref(''), checked = ref(false), busy = ref(false), error = ref('')
let ticket = 0
onBeforeUnmount(() => { ticket++ })
watch(() => props.pool, pool => {
  ticket++; busy.value = false; error.value = ''
  if (!pool) return
  const known = props.rules.find(rule => rule.pool_id === pool)
  shown.value = pool; limit.value = known?.s_hard_pity ?? ''; note.value = known?.source_note || ''; checked.value = false
}, { immediate: true })
const valid = computed(() => Number.isInteger(Number(limit.value)) && Number(limit.value) >= 1 && Number(limit.value) <= 1000 && !!note.value.trim() && checked.value)
async function save() {
  if (!valid.value || busy.value) return
  const mine = ++ticket
  busy.value = true; error.value = ''
  try { await saveLedgerRule({ pool_id: shown.value, s_hard_pity: Number(limit.value), reset_reward_type: resetReward(shown.value), source_note: note.value.trim(), confirmed: true }); if (mine === ticket) emit('saved') }
  catch (failure) { if (mine === ticket && failure.name !== 'AbortError') error.value = failure.message }
  finally { if (mine === ticket) busy.value = false }
}
</script>
<template>
  <Dialog :open="!!pool" @update:open="open => { if (!open) emit('close') }"><DialogContent>
    <DialogHeader><DialogTitle>{{ poolLabel(shown) }}的规则</DialogTitle><DialogDescription>记录完整而且奖励类型明确时，按这条规则显示距 S 保底还有多少抽。</DialogDescription></DialogHeader>
    <form id="ledger-rule" @submit.prevent="save"><FieldGroup>
      <Field><FieldLabel for="rule-limit">最多多少抽必出 S</FieldLabel><Input id="rule-limit" v-model="limit" type="number" min="1" max="1000" inputmode="numeric" required :disabled="busy" /></Field>
      <Field><FieldLabel for="rule-note">依据</FieldLabel><Input id="rule-note" v-model="note" maxlength="200" required placeholder="例如：游戏内这个卡池的规则，核对日期" :disabled="busy" /></Field>
      <p class="text-muted-foreground text-[13px]">抽到{{ resetReward(shown) === 'arc' ? ' S 弧盘' : ' S 角色' }}后重新计数，这一点由卡池决定。</p>
      <label class="flex min-h-8 items-center gap-2.5"><Checkbox v-model="checked" :disabled="busy" />已经核对过游戏内的规则</label>
    </FieldGroup></form>
    <p v-if="error" role="alert" class="text-destructive">{{ error }}</p>
    <DialogFooter><Button variant="outline" @click="emit('close')">取消</Button><Button type="submit" form="ledger-rule" :disabled="busy || !valid">{{ busy ? '正在保存' : '保存规则' }}</Button></DialogFooter>
  </DialogContent></Dialog>
</template>
