<script setup>
import { computed, onBeforeUnmount, ref, watch } from 'vue'
import { requestJson, subscribeSessionInvalidation } from '../../http-client.js'
import { confirm } from '@/app/confirm.js'
import { GAMES } from '@/app/games.js'
import { useWorkspace } from '@/app/workspace.js'
import { Button } from '@/components/ui/button'
import SettingsPanel from './SettingsPanel.vue'
import SettingRow from './SettingRow.vue'
import CheckinResults from './CheckinResults.vue'
import { checkinDays, kinds, notifications, slots } from './checkin.js'

const { state } = useWorkspace()
const prefs = ref(null), busy = ref(''), error = ref(''), expanded = ref(false)
const stale = ref(false)
const revision = computed(() => {
  const value = prefs.value?.revision
  return !stale.value && typeof value === 'string' && value.trim() ? value : null
})
const readOnly = computed(() => !!busy.value || !revision.value)
const days = ref([]), picked = ref(null), result = ref(null)
const groups = computed(() => GAMES.map(({ game_id: game, display_name: name }) => ({
  game, name, accounts: prefs.value.accounts.filter(account => account.game === game),
  options: Object.entries(kinds).map(([kind, label]) => {
    const cap = prefs.value.capabilities[game]?.[kind]
    const readOnly = game === 'wuthering_waves' && kind === 'community'
    const writable = !readOnly && cap?.writable === true
    return { game, kind, label, title: name + label, writable, readOnly,
      timed: writable && Number.isInteger(cap.refresh_minute) && cap.refresh_minute >= 0 && cap.refresh_minute < 1440,
      chosen: !readOnly && !!prefs.value.games[game]?.[kind], confirmed: !readOnly && !!prefs.value.confirmed[game]?.[kind] }
  }),
})))
const options = computed(() => groups.value.flatMap(group => group.options))
const timed = computed(() => options.value.filter(item => item.timed))
const previous = computed(() => options.value.some(item => item.confirmed))
const selected = computed(() => timed.value.filter(item => item.chosen))
const first = computed(() => !previous.value && !options.value.some(item => item.chosen))
const available = computed(() => groups.value.flatMap(group => group.options.filter(item => item.writable &&
  group.accounts.some(a => !excluded(a) && (item.kind === 'community' || a.roles.some(r => !prefs.value.excluded_roles.includes(r.role_id)))))))
const excluded = account => prefs.value.excluded_accounts.includes(account.account_id)
const scope = items => items.map(item => item.title).join('、')
const risk = '平台可能要求本人验证或限制账号。'
const failures = {
  load: '暂时无法读取签到设置，请稍后刷新。',
  save: '未确认设置是否保存，请刷新后核对。',
  run: '未收到完整回执，请查看签到记录核对，避免重复操作。',
  history: '暂时无法读取签到记录，请稍后重试。',
}
const confirmationRequired = new Error('confirmation_required')
let generation = 0
function clear() {
  generation++
  stale.value = false
  prefs.value = result.value = picked.value = null
  days.value = []
  busy.value = error.value = ''
}
const stop = subscribeSessionInvalidation(clear)
onBeforeUnmount(() => { stop(); clear() })

async function perform(task, action) {
  if (busy.value) return
  const mine = generation, current = () => mine === generation
  busy.value = task
  error.value = ''
  try { await action(current) }
  catch (failure) {
    if (!current() || failure.name === 'AbortError') return
    if (failure === confirmationRequired) stale.value = true
    else error.value = failures[task]
  } finally { if (current()) busy.value = '' }
}
async function readResponse(response) {
  const data = await response.json()
  if (response.status === 400 && data?.detail === 'confirmation_required') throw confirmationRequired
  if (!response.ok) throw new Error('签到请求失败')
  return data
}
async function settings(body) {
  const data = await requestJson('/api/checkin/settings', {
    timeoutMs: 15000, readResponse, ...(body && { method: 'POST', body }),
  })
  if (!Array.isArray(data?.accounts) || !data.games || !data.confirmed || !data.capabilities ||
      !Array.isArray(data.excluded_accounts) || !Array.isArray(data.excluded_roles) ||
      !data.accounts.every(account => Array.isArray(account.roles))) throw new Error('签到设置响应异常')
  return data
}
function refresh() {
  clear()
  perform('load', async current => {
    const data = await settings()
    if (current()) prefs.value = data
  })
}
watch(() => JSON.stringify(state.accounts.map(a => [a.account_id, a.version, a.state, a.roles])), refresh, { immediate: true })
defineExpose({ refresh })

function save(body, question) {
  const snapshot = revision.value
  if (!snapshot) return
  return perform('save', async current => {
    if (question && (!await confirm(question) || !current())) return
    const data = await settings({ ...body, if_revision: snapshot })
    if (current()) prefs.value = data
  })
}
function authorize(body, items) {
  return save({ ...body, confirm: true }, { title: '确认开启自动签到？', action: '同意并开启',
    text: '每天自动签到：' + scope(items) + '。使用现有授权，跳过已排除的账号和角色。新绑定也会沿用所选项目。' + risk })
}
function toggle() {
  if (prefs.value.enabled) return save({ enabled: false })
  if (first.value) {
    const games = {}
    for (const { game, kind } of timed.value) (games[game] ??= {})[kind] = true
    return authorize({ enabled: true, games }, timed.value)
  }
  if (selected.value.some(item => !item.confirmed)) return authorize({ enabled: true }, selected.value)
  return save({ enabled: true })
}
function choose(item) {
  const body = { games: { [item.game]: { [item.kind]: !item.chosen } } }
  if (!item.chosen && prefs.value.enabled && !item.confirmed) return authorize(body, [...selected.value, item])
  return save(body)
}
function exclude(key, id) {
  const ids = prefs.value[key]
  save({ [key]: ids.includes(id) ? ids.filter(value => value !== id) : [...ids, id] })
}
function change(event, key) {
  const value = event.target.value
  event.target.value = prefs.value[key]
  save({ [key]: value })
}
function run() {
  const snapshot = revision.value
  if (!snapshot) return
  perform('run', async current => {
    if (!await confirm({ title: '立即签到？', action: '立即签到',
      text: scope(available.value) + '。本次执行所有可用项目，跳过已排除的账号和角色，不改变自动设置。' + risk }) || !current()) return
    result.value = picked.value = null
    const data = await requestJson('/api/checkin/run', { method: 'POST', body: { if_revision: snapshot }, timeoutMs: 120000, readResponse })
    if (!Array.isArray(data.items)) throw new Error('签到回执异常')
    if (current()) result.value = data.items
  })
}
function history() {
  if (picked.value) { picked.value = null; return }
  perform('history', async current => {
    const data = await requestJson('/api/checkin/history?days=30', { timeoutMs: 15000 })
    if (!current()) return
    days.value = checkinDays(data.items, data.today)
    picked.value = days.value.at(-1)
    result.value = null
  })
}
</script>

<template>
  <SettingsPanel title="自动签到" :note="prefs ? prefs.enabled ? '已开启 · ' + slots[prefs.slot] : previous ? '已暂停' : '未开启' : ''">
    <template #actions><Button variant="ghost" size="sm" aria-label="刷新签到设置" :disabled="!!busy" @click="refresh">刷新</Button></template>
    <p v-if="error" role="alert" class="text-destructive pb-3 text-sm">{{ error }}</p>
    <p v-if="prefs && !revision" role="alert" class="text-destructive pb-3 text-sm">
      {{ stale ? '签到范围已变' : '无法核实签到设置版本' }}，请先刷新并核对范围，再操作。
    </p>
    <p v-if="busy === 'load'" role="status" class="pb-3 text-sm">正在读取签到设置…</p>
    <template v-if="prefs">
      <SettingRow :name="selected.length ? scope(selected) : timed.length ? '选择自动签到项目' : '自动签到暂未开放'"
        :note="available.length ? '手动签到会执行全部可用项目，保留排除设置。' : '暂无可手动签到的项目，请检查授权和开放范围。'">
        <Button variant="outline" :disabled="readOnly || !available.length" @click="run">{{ busy === 'run' ? '签到中…' : '立即签到' }}</Button>
        <Button variant="outline" :disabled="!!busy" :aria-expanded="!!picked" @click="history">{{ picked ? '收起记录' : '签到记录' }}</Button>
        <Button variant="secondary" :aria-expanded="expanded" @click="expanded = !expanded">{{ expanded ? '收起设置' : '签到设置' }}</Button>
      </SettingRow>
      <div v-if="result" role="status" class="border-t py-3 text-sm">
        <strong>{{ result.length ? '本次结果' : '没有可执行的项目' }}</strong>
        <CheckinResults :items="result" :accounts="prefs.accounts" />
      </div>
      <div v-if="picked" class="grid gap-4 border-t py-4 md:grid-cols-2 md:gap-8">
        <div>
          <h3 class="mb-2 text-sm font-semibold">最近 30 天 · 按平台签到日</h3>
          <div class="grid grid-cols-5 gap-1 sm:grid-cols-6" role="group" aria-label="签到日历">
            <button v-for="day in days" :key="day.date" class="min-h-12 rounded-lg text-xs tabular-nums"
              :aria-label="day.date + ' ' + day.label"
              :aria-pressed="picked.date === day.date" :class="picked.date === day.date ? 'bg-primary text-primary-foreground' : 'bg-muted hover:bg-accent'"
              @click="picked = day">
              {{ day.date.slice(5).replace('-', '/') }}
              <span class="block" :class="day.items.length ? 'font-semibold' : 'opacity-70'">{{ day.label }}</span>
            </button>
          </div>
        </div>
        <div class="min-w-0 text-sm" aria-live="polite">
          <strong>{{ picked.date }}</strong>
          <CheckinResults v-if="picked.items.length" :items="picked.items" :accounts="prefs.accounts" />
          <p v-else class="text-muted-foreground mt-2">当天暂无记录。</p>
        </div>
      </div>
      <div v-if="expanded">
        <SettingRow name="每天自动签到" :note="first && timed.length ? '首次开启默认选择所有已开放项目，也可以先在下方勾选。' : '修改后自动保存。暂停时保留选择，新绑定沿用已选项目。'">
          <Button :disabled="readOnly || (!prefs.enabled && !(first ? timed : selected).length)" @click="toggle">
            {{ prefs.enabled ? '暂停' : previous ? '恢复' : '开启' }}自动签到
          </Button>
        </SettingRow>
        <div class="grid gap-3 border-t py-4 text-sm sm:grid-cols-2">
          <label v-for="(values, key) in { slot: slots, notify: notifications }" :key="key" class="flex min-w-0 flex-wrap items-center gap-2">
            {{ key === 'slot' ? '时段（北京时间）' : 'QQ 私聊通知' }}
            <select class="bg-card min-h-11 max-w-full grow rounded-lg border px-2" :disabled="readOnly" :value="prefs[key]" @change="change($event, key)">
              <option v-for="(value, id) in values" :key="id" :value="id">{{ value }}</option>
            </select>
          </label>
        </div>
        <p class="text-muted-foreground pb-3 text-[13px]">排除账号会跳过其所有角色和社区。排除角色只跳过该角色的游戏签到。手动签到同样适用。</p>
        <div class="grid gap-x-6 md:grid-cols-3">
          <section v-for="group in groups" :key="group.game" class="min-w-0 border-t py-3 text-sm">
            <h3 class="text-[15px] font-semibold">{{ group.name }}</h3>
            <div class="flex flex-wrap gap-x-4">
              <label v-for="item in group.options" :key="item.kind" class="flex min-h-11 items-center gap-2">
                <input type="checkbox" :aria-label="item.title + '签到'" :disabled="readOnly || (!item.timed && !item.chosen)"
                  :checked="item.chosen" @click.prevent="choose(item)" />
                {{ item.label }}<span v-if="!item.timed" class="text-muted-foreground text-xs">{{ item.readOnly ? '只读' : item.writable ? '仅手动' : '未开放' }}</span>
              </label>
            </div>
            <p v-if="group.game === 'wuthering_waves'" class="text-muted-foreground mb-2 text-[13px]">
              社区奖励请到<a class="underline underline-offset-4" href="https://www.kurobbs.com/" target="_blank" rel="noopener noreferrer">库街区</a>手动领取。
            </p>
            <p v-if="group.game === 'endfield'" class="text-muted-foreground mb-2 text-[13px]">仅限森空岛已授权角色，缺少角色请补充授权。</p>
            <p v-if="!group.accounts.length" class="text-muted-foreground">暂无有效授权</p>
            <div v-for="(account, index) in group.accounts" :key="account.account_id" class="border-t border-dashed [overflow-wrap:anywhere]">
              <label class="flex min-h-11 items-center gap-2">
                <input type="checkbox" :aria-label="'排除账号 ' + group.name + ' ' + (index + 1)" :disabled="readOnly"
                  :checked="excluded(account)" @click.prevent="exclude('excluded_accounts', account.account_id)" />
                排除账号 {{ index + 1 }} · {{ account.channel === 'bilibili' ? 'B 服' : account.channel === 'official' ? '官服' : account.channel }}
                {{ account.server === 'cn' ? '国服' : account.server }}
              </label>
              <label v-for="role in account.roles" :key="role.role_id" class="flex min-h-11 items-center gap-2 pl-5">
                <input type="checkbox" :aria-label="'排除角色 ' + role.display_name" :disabled="readOnly || excluded(account)"
                  :checked="prefs.excluded_roles.includes(role.role_id)" @click.prevent="exclude('excluded_roles', role.role_id)" />
                排除 {{ role.display_name || '未命名角色' }}
              </label>
            </div>
          </section>
        </div>
      </div>
    </template>
  </SettingsPanel>
</template>

<style scoped>
input { width: 1rem; height: 1rem; flex-shrink: 0; accent-color: var(--primary); }
label:has(:disabled) { color: var(--muted-foreground); }
</style>
