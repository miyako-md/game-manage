<script setup>
import { onBeforeUnmount, ref, shallowRef, watch } from 'vue'
import { getAccountScope, subscribeSessionInvalidation } from '../../http-client.js'
import { linkedFile, readLinkedFile } from '../../gacha-file.js'
import { Button } from '@/components/ui/button'

/**
 * A record file the browser remembers for this character (Chromium only). Its content is read when the
 * reader asks, handed over as `preview`, and imported only after the reader confirms there.
 * `account` is the identity the file must match: "role:server" for Wuwa, the role for NTE.
 */
const props = defineProps({ game: { type: String, required: true }, account: { type: String, default: '' }, busy: Boolean })
const emit = defineEmits(['preview', 'clear'])
const supported = typeof globalThis.showOpenFilePicker === 'function' && !!globalThis.indexedDB
const handle = shallowRef(null), waiting = ref(false), error = ref('')
let generation = 0
function storageKey() {
  const scope = getAccountScope(), provider = props.game === 'wuwa' ? 'kuro' : 'tajiduo', target = scope?.sources?.[provider] ?? scope
  return props.account && target?.account_id && target.role_id && target.provider === provider ? JSON.stringify([props.game, props.account, target.account_id, target.role_id]) : ''
}
function reset() { generation++; handle.value = null; waiting.value = false; error.value = '' }
const stop = subscribeSessionInvalidation(reset)
onBeforeUnmount(() => { stop(); reset() })
watch(() => props.account, async () => {
  reset()
  const mine = generation, key = storageKey()
  if (!key || !supported) return
  waiting.value = true
  try { const saved = await linkedFile(key, 'get'); if (mine === generation && key === storageKey()) handle.value = saved }
  catch { if (mine === generation) error.value = '这个浏览器不能记住文件，请使用普通的文件导入。' } finally { if (mine === generation) waiting.value = false }
}, { immediate: true, flush: 'sync' })
async function use(action) {
  const key = storageKey()
  if (!key || waiting.value || props.busy) return
  const mine = ++generation, current = () => mine === generation && key === storageKey()
  waiting.value = true; error.value = ''; emit('clear')
  try {
    if (action === 'forget') { await linkedFile(key, 'delete'); if (current()) handle.value = null; return }
    let file = handle.value
    if (action === 'pick') [file] = await globalThis.showOpenFilePicker({ multiple: false, types: [{ description: '抽卡记录', accept: { 'application/json': ['.json'] } }] })
    else if (await file.requestPermission({ mode: 'read' }) !== 'granted') throw new Error('没有得到读取许可，请重新关联文件。')
    if (!current()) return
    const data = await readLinkedFile(await file.getFile(), props.game, props.account)
    if (!current()) return
    if (action === 'pick') { await linkedFile(key, 'put', file); if (!current()) return; handle.value = file }
    if (!props.busy) emit('preview', data)
  } catch (failure) { if (current() && failure.name !== 'AbortError') error.value = failure.name === 'Error' ? failure.message : '无法读取文件，请重新关联或手动选择。' }
  finally { if (mine === generation) waiting.value = false }
}
</script>
<template>
  <div v-if="supported && storageKey()">
    <div class="flex flex-wrap gap-2"><Button v-if="handle" size="sm" :disabled="busy || waiting" @click="use('read')">从关联的文件更新</Button><Button size="sm" variant="outline" :disabled="busy || waiting" @click="use('pick')">{{ handle ? '更换文件' : '关联一个记录文件' }}</Button><Button v-if="handle" size="sm" variant="ghost" :disabled="busy || waiting" @click="use('forget')">解除关联</Button></div>
    <p v-if="error" role="alert" class="text-destructive mt-2 text-[13px]">{{ error }}</p><p v-else class="text-muted-foreground mt-2 text-[13px]">浏览器会记住选中的 JSON。原文件更新后点一下，核对预览，确认后才导入。</p>
  </div>
</template>
