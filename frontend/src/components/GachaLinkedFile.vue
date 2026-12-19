<script setup>
import { ref, shallowRef, watch, onBeforeUnmount } from 'vue'
import { getAccountScope, isCloudMode, subscribeSessionInvalidation } from '../http-client.js'
import { linkedFile, readLinkedFile } from '../gacha-file.js'

const props = defineProps({ game: String, account: String, busy: Boolean })
const emit = defineEmits(['preview', 'clear'])
const supported = typeof globalThis.showOpenFilePicker === 'function' && !!globalThis.indexedDB
const handle = shallowRef(null), waiting = ref(false), error = ref('')
function scopeKey() {
  if (!props.account) return ''
  const scope = getAccountScope()
  const provider = props.game === 'wuwa' ? 'kuro' : 'tajiduo'
  const target = scope?.sources?.[provider] ?? scope
  if (isCloudMode() && (!target?.account_id || !target.role_id || target.provider !== provider)) return ''
  return JSON.stringify([props.game, props.account, target?.account_id, target?.role_id])
}
let generation = 0
function reset() {
  generation++
  handle.value = null
  waiting.value = false
  error.value = ''
}
const unsubscribe = subscribeSessionInvalidation(reset)
onBeforeUnmount(() => { unsubscribe(); reset() })
watch(() => props.account, async () => {
  reset()
  const id = generation, key = scopeKey()
  if (!key || !supported) return
  waiting.value = true
  try {
    const saved = await linkedFile(key, 'get')
    if (id === generation && key === scopeKey()) handle.value = saved
  } catch { if (id === generation) error.value = '此浏览器无法记住文件，可使用普通文件导入' }
  finally { if (id === generation) waiting.value = false }
}, { immediate: true, flush: 'sync' })

async function update(action) {
  const key = scopeKey()
  if (!key || waiting.value || props.busy) return
  const id = ++generation
  const current = () => id === generation && key === scopeKey()
  waiting.value = true
  error.value = ''
  emit('clear')
  try {
    if (action === 'forget') {
      await linkedFile(key, 'delete')
      if (current()) handle.value = null
      return
    }
    let selected = handle.value
    if (action === 'pick') {
      const files = await globalThis.showOpenFilePicker({
        multiple: false, types: [{ description: '抽卡记录', accept: { 'application/json': ['.json'] } }],
      })
      selected = files[0]
    } else if (await selected.requestPermission({ mode: 'read' }) !== 'granted') {
      throw Error('未获得读取许可，请重新关联文件')
    }
    if (!current()) return
    const data = await readLinkedFile(await selected.getFile(), props.game, props.account)
    if (!current()) return
    if (action === 'pick') {
      await linkedFile(key, 'put', selected)
      if (!current()) return
      handle.value = selected
    }
    if (!props.busy) emit('preview', data)
  } catch (e) {
    if (current() && e.name !== 'AbortError')
      error.value = e.name === 'Error' ? e.message : '无法读取，请重新关联或手动选择文件'
  } finally { if (id === generation) waiting.value = false }
}
</script>
<template>
  <div v-if="supported && scopeKey()" class="linked-file">
    <div class="toolbar">
      <button v-if="handle" type="button" class="ui-button small-button primary" :disabled="busy || waiting" @click="update('read')">从关联文件更新预览</button>
      <button type="button" class="ui-button small-button" :disabled="busy || waiting" @click="update('pick')">{{ handle ? '更换文件' : '关联逐抽文件并预览' }}</button>
      <button v-if="handle" type="button" class="ui-button small-button" :disabled="busy || waiting" @click="update('forget')">解除关联</button>
    </div>
    <p v-if="error" role="alert">{{ error }}</p>
    <p v-else>浏览器记住所选 JSON。更新原文件后点预览，管家核验记录，确认后才导入。</p>
  </div>
</template>
<style scoped>
.linked-file { display:grid; gap:6px; min-width:0; }
.toolbar { display:flex; flex-wrap:wrap; gap:8px; }
p { margin:0; font-size:13px; color:var(--text-body); line-height:1.6; }
</style>
