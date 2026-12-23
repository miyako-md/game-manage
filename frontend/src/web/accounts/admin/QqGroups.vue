<script setup>
import { ref } from 'vue'
import { getGroupSettings, saveGroupSettings } from '../../../reminders-api.js'
import { Button } from '@/components/ui/button'
import { Checkbox } from '@/components/ui/checkbox'
import { Field, FieldDescription, FieldGroup, FieldLabel, FieldLegend, FieldSet } from '@/components/ui/field'
import { Input } from '@/components/ui/input'
import { GAMES } from '@/app/games.js'
import SettingRow from '../SettingRow.vue'
import MoreButton from './MoreButton.vue'

const open = ref(false), group = ref(''), loaded = ref(''), settings = ref(null), busy = ref(false), error = ref(''), note = ref('')
async function run(action) { if (busy.value) return; busy.value = true; error.value = note.value = ''; try { await action() } catch (failure) { error.value = failure.message } finally { busy.value = false } }
const load = () => { const id = group.value.trim(); if (id) run(async () => { settings.value = null; const answer = await getGroupSettings(id); settings.value = answer.settings; loaded.value = id }) }
const save = () => { if (settings.value && group.value.trim() === loaded.value) run(async () => { await saveGroupSettings(loaded.value, { ...settings.value, quiet_start: settings.value.quiet_start || null, quiet_end: settings.value.quiet_end || null }); note.value = '群设置已保存。' }) }
function allow(game, on) { const rest = settings.value.allowed_games.filter(id => id !== game); settings.value.allowed_games = on ? [...rest, game] : rest }
</script>
<template>
  <SettingRow name="QQ 群设置" note="每个群可以查询哪些游戏、怎样回复、多久能查一次">
    <MoreButton v-model="open" label="设置" of="QQ 群设置" />
    <template v-if="open" #more><div class="max-w-xl">
    <form @submit.prevent="load"><Field><FieldLabel for="qq-group">群标识</FieldLabel><div class="flex gap-2"><Input id="qq-group" v-model="group" maxlength="256" autocomplete="off" :disabled="busy" /><Button type="submit" variant="outline" class="shrink-0" :disabled="busy || !group.trim()">读取设置</Button></div></Field></form>
    <p v-if="error" role="alert" class="text-destructive mt-2">{{ error }}</p><p v-if="note" role="status" class="mt-2">{{ note }}</p>
    <form v-if="settings" class="mt-4 border-t pt-4" @submit.prevent="save"><FieldGroup>
      <p v-if="group.trim() !== loaded" class="text-destructive">群标识改过了，请重新读取后再保存。</p>
      <FieldSet><FieldLegend variant="label">可以查询的游戏</FieldLegend><div class="flex flex-wrap gap-x-5 gap-y-2"><label v-for="game in GAMES" :key="game.game_id" class="flex min-h-8 items-center gap-2 pointer-coarse:min-h-11"><Checkbox :model-value="settings.allowed_games.includes(game.game_id)" @update:model-value="on => allow(game.game_id, on)" />{{ game.display_name }}</label></div><FieldDescription>限制之后，群里查询要带上游戏名。</FieldDescription></FieldSet>
      <label class="flex items-center gap-2"><Checkbox v-model="settings.image_preference" />用图片回复查询结果</label>
      <Field><FieldLabel for="qq-limit">每分钟最多查询几次</FieldLabel><Input id="qq-limit" v-model.number="settings.requests_per_minute" type="number" min="1" max="60" required class="w-28" /></Field>
      <Button type="submit" class="self-start" :disabled="busy || group.trim() !== loaded">保存群设置</Button>
    </FieldGroup></form>
    </div></template>
  </SettingRow>
</template>
