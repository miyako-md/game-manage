<script setup>
import { computed, ref } from 'vue'
import { toast } from 'vue-sonner'
import { useWuwaRequest } from '../../../wuwa-api.js'
import { value } from '../../../wuwa-display.js'
import { Button } from '@/components/ui/button'
import { Field, FieldLabel } from '@/components/ui/field'
import { Input } from '@/components/ui/input'
import { Select, SelectContent, SelectGroup, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import Block from '@/components/Block.vue'
import Meter from '@/components/Meter.vue'
import { poolNames, poolRows } from './gacha.js'

/** Pulls, rarities and pity per pool. How far a limit is comes only from a rule the reader wrote. */
const props = defineProps({ archive: { type: Object, required: true }, accountKey: { type: String, required: true } })
const emit = defineEmits(['saved'])
const rows = computed(() => poolRows(props.archive)), longest = computed(() => Math.max(1, ...rows.value.map(row => row.total || 0)))
const SHADES = { 5: 'bg-(--line)', 4: 'bg-[color-mix(in_oklab,var(--line)_50%,var(--background))]', 3: 'bg-[color-mix(in_oklab,var(--line)_20%,var(--background))]', unknown: 'bg-input' }
const pool = ref('1'), hard = ref(''), version = ref(''), busy = ref(false), error = ref(''), request = useWuwaRequest(() => props.accountKey)
async function saveRule() {
  const limit = Number(hard.value)
  if (!Number.isInteger(limit) || limit < 1 || limit > 10000 || !version.value.trim()) { error.value = '保底上限请填 1 至 10000 的整数，并写明规则依据。'; return }
  busy.value = true; error.value = ''
  try { if (await request.run('gacha/rules', { pool: pool.value, hard_pity: limit, reset_rarity: '5', version: version.value.trim(), sharing: 'independent', basis: 'user_configured' })) { toast.success('保底规则已保存'); emit('saved') } }
  catch (failure) { error.value = failure.message } finally { busy.value = false }
}
</script>
<template>
  <Block title="各卡池" note="UP 保底状态未知">
    <ul>
      <li v-for="row in rows" :key="row.id" class="grid grid-cols-2 items-center gap-x-6 gap-y-2 border-b py-3 md:grid-cols-[minmax(0,12rem)_minmax(0,1fr)_12rem]">
        <p class="font-medium [overflow-wrap:anywhere] max-md:col-span-2">{{ row.name }}</p>
        <div class="min-w-0 max-md:col-span-2"><div class="flex items-center gap-3"><span class="flex h-2.5 gap-px" :style="{ width: (row.total || 0) / longest * 78 + '%' }" aria-hidden="true"><i v-for="part in row.rarities" :key="part.rarity" class="h-full min-w-px last:rounded-r-[2px]" :class="SHADES[part.rarity] || SHADES.unknown" :style="{ flex: part.count }" /></span><span class="shrink-0"><b class="font-semibold">{{ value(row.total) }}</b> 抽</span></div><p class="text-muted-foreground mt-1 text-[13px]">{{ row.rarities.map(part => `${part.label} ${part.count}`).join('，') || '稀有度未提供' }}</p></div>
        <div class="max-md:col-span-2"><p v-if="row.pity === '未知'" class="text-muted-foreground">垫抽未知</p><p v-else>已垫 <b class="text-lg font-semibold">{{ row.pity }}</b> 抽<span v-if="row.left != null" class="text-muted-foreground">，距上限 {{ row.left }} 抽</span></p><Meter v-if="row.gauge" class="mt-1" :value="row.gauge.value" :max="row.gauge.max" game="wuthering_waves" :label="row.name + '的垫抽'" /></div>
      </li>
    </ul>
    <p class="text-muted-foreground mt-2 text-[13px]">≥ 表示只能给出下限。垫抽是导入时的状态。</p>
    <details class="mt-3"><summary class="cursor-pointer font-medium">垫抽的依据和保底规则</summary>
      <ul class="mt-2"><li v-for="row in rows" :key="row.id" class="border-b py-2"><span class="font-medium">{{ row.name }}</span><span class="text-muted-foreground block text-[13px]">{{ row.basis }}。{{ row.missing.length ? `还缺少：${row.missing.join('、')}。` : '' }}</span></li></ul>
      <form class="mt-4 grid items-end gap-3 sm:grid-cols-[minmax(0,1.2fr)_8rem_minmax(0,1.4fr)_auto]" @submit.prevent="saveRule">
        <Field><FieldLabel for="rule-pool">卡池</FieldLabel><Select v-model="pool"><SelectTrigger id="rule-pool" class="w-full"><SelectValue /></SelectTrigger><SelectContent><SelectGroup><SelectItem v-for="(name, id) in poolNames(archive)" :key="id" :value="id">{{ name }}</SelectItem></SelectGroup></SelectContent></Select></Field>
        <Field><FieldLabel for="rule-limit">五星保底上限</FieldLabel><Input id="rule-limit" v-model="hard" inputmode="numeric" placeholder="抽数" /></Field>
        <Field><FieldLabel for="rule-basis">规则版本或依据</FieldLabel><Input id="rule-basis" v-model="version" maxlength="512" placeholder="例如 3.8 版本唤取说明" /></Field>
        <Button type="submit" :disabled="busy">保存规则</Button>
      </form>
      <p class="mt-2 text-[13px]" :class="error ? 'text-destructive' : 'text-muted-foreground'" role="status">{{ error || '规则由你填写，只用于这个卡池，各卡池分开计算。这里没有官方规则。' }}</p>
    </details>
  </Block>
</template>
