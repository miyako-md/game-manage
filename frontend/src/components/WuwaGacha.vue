<script setup>
import GachaAnalytics from './GachaAnalytics.vue'
import { isCloudMode } from '../http-client.js'
const cloudMode = isCloudMode()
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useWuwaRequest } from '../wuwa-api.js'
import { cleanWuwaLink } from '../wuwa-clipboard.js'
import { value, list, stamp } from '../wuwa-display.js'
import { poolPulls, rarityTotals, recentGold } from '../wuwa-charts.js'
import { gachaItemIcon } from '../wuwa-icons.js'
import WuwaDrawTable from './WuwaDrawTable.vue'
import BarChart from './BarChart.vue'
import DonutChart from './DonutChart.vue'
import HRail from './HRail.vue'
import WuwaIcon from './WuwaIcon.vue'
import InfoHint from './InfoHint.vue'
import WuwaGachaImport from './WuwaGachaImport.vue'
import WuwaGachaSummary from './WuwaGachaSummary.vue'
import { gachaSource } from '../wuwa-gacha.js'
const props = defineProps({ accountKey: { type: String, default: '' }, snapshot: {type:Object,default:null}, imageMode:{type:Boolean,default:false} })
const archive = ref(props.imageMode ? props.snapshot : null),
  url = ref(''),
  linkPreview = ref(null),
  outcome = ref(null),
  error = ref(''),
  busy = ref(false),
  offset = ref(0)
let generation = 0
onBeforeUnmount(() => { generation++; clearInput() })
function clearInput() {
  url.value = ''
}
function reset() {
  generation++
  clearInput()
  archive.value = null
  outcome.value = null
  linkPreview.value = null
  error.value = ''
  busy.value = false
  offset.value = 0
}
const request = useWuwaRequest(() => props.accountKey, reset)
async function load(page = 0) {
  generation++
  busy.value = true
  error.value = ''
  try {
    const result = await request.run(`gacha?limit=50&offset=${page}`)
    if (!result) return
    archive.value = result
    offset.value = page
    busy.value = false
  } catch (e) {
    error.value = e.message
    busy.value = false
  }
}
async function perform(body) {
  try {
    const result = await request.run('gacha/import', body)
    if (!result) return
    outcome.value = result
    await load(0)
  } catch (e) {
    error.value = e.message
    busy.value = false
  } finally {
    clearInput()
  }
}
async function importUrl() {
  if (busy.value || !url.value.trim()) return
  const submitted = url.value.trim()
  return previewLink(submitted)
}
async function fromClipboard() {
  if (busy.value || props.imageMode || !props.accountKey) return
  const ticket = ++generation, owner = props.accountKey
  importOpen.value = true
  importDecided = true
  error.value = ''
  outcome.value = linkPreview.value = null
  clearInput()
  busy.value = true
  try {
    const text = await navigator.clipboard.readText()
    if (generation !== ticket || props.accountKey !== owner || props.imageMode) return
    const submitted = cleanWuwaLink(text, owner)
    if (!submitted) {
      error.value = '未识别到匹配当前账号和区服的鸣潮官方记录链接。请检查后重试，或手动粘贴。'
      return
    }
    await previewLink(submitted)
  } catch {
    if (generation === ticket) error.value = '无法读取剪贴板，请允许读取权限或手动粘贴。'
  } finally {
    if (generation === ticket) busy.value = false
  }
}
async function previewLink(submitted) {
  const ticket = ++generation
  clearInput()
  outcome.value = null
  linkPreview.value = null
  error.value = ''
  busy.value = true
  try {
    const preview = await request.run('gacha/preview', { url: submitted })
    if (generation === ticket) linkPreview.value = preview
  } catch (e) {
    if (generation === ticket) error.value = e.message
  } finally {
    if (generation === ticket) busy.value = false
  }
}
function confirmUrl() {
  if (busy.value || !linkPreview.value) return
  const preview_id = linkPreview.value.preview_id
  linkPreview.value = null
  busy.value = true
  return perform({ preview_id })
}
onMounted(() => { if (!props.imageMode) load() })
watch(
  () => props.accountKey,
  () => {
    importDecided = false
    if (!props.imageMode) load()
  },
)
// The import form opens by itself only when the first archive read for an
// account is empty; after that it stays as the user left it, so a successful
// import does not fold it away mid-use.
const importOpen = ref(false)
let importDecided = false
watch(archive, (loaded) => {
  if (importDecided || !loaded) return
  importDecided = true
  importOpen.value = loaded.state === 'need_import' || !loaded.total
})
const poolNames = computed(() =>
  Object.fromEntries(
    list(archive.value?.pools)
      .filter((p) => p.pool != null && p.name)
      .map((p) => [p.pool, p.name]),
  ),
)
function byPool(rows) {
  const groups = new Map()
  for (const row of list(rows)) {
    const key = row.pool == null ? '' : String(row.pool)
    if (!groups.has(key)) groups.set(key, {key, name: poolNames.value[key] || (key ? `卡池 ${key}` : '未知卡池'), rows: []})
    groups.get(key).rows.push(row)
  }
  return [...groups.values()]
}
const goldGroups = computed(() => byPool(archive.value?.gold))
const recordGroups = computed(() => byPool(archive.value?.items))
// Coverage bounds are record times in the source time zone: reformat, never convert.
const SOURCE_TIME = /^(\d{4}-\d{2}-\d{2})[T ](\d{2}:\d{2})/
function sourceTime(v) {
  const match = typeof v === 'string' ? v.match(SOURCE_TIME) : null
  return match ? `${match[1]} ${match[2]}` : value(v)
}
// Rarity colours: fills use the vivid gold, never the text ink.
const RARITY_SERIES = {
  3: 'color-mix(in srgb, var(--text-faint) 45%, var(--track))',
  4: 'var(--chart-7)',
  5: 'var(--wuwa-vivid)',
}
const rarityParts = computed(() =>
  rarityTotals(archive.value?.pools).map(({ rarity, value }) => ({
    label: rarity === 'unknown' ? '稀有度未知' : `${rarity} 星`,
    value,
    color: RARITY_SERIES[rarity] || 'var(--border-strong)',
  })),
)
const pullBars = computed(() => poolPulls(archive.value?.pools))
const goldShare = computed(() => {
  const total = archive.value?.total, gold = archive.value?.gold_total
  return typeof total === 'number' && total > 0 && typeof gold === 'number' ? `${((gold / total) * 100).toFixed(1)}%` : null
})
// The five-star rail: newest first, the latest one saturated. The image table uses the same exact catalog artwork.
const goldRail = computed(() => recentGold(archive.value?.gold, 12))
function rarities(pool) {
  return Object.entries(pool.rarity_distribution || {})
    .map(([rarity, count]) => ({
      rarity,
      count,
      label: rarity === 'unknown' ? '稀有度未知' : `${rarity} 星`,
      size: typeof count === 'number' && count > 0 ? count : 0,
      series: RARITY_SERIES[rarity] || 'var(--border-strong)',
    }))
    .sort(
      (a, b) =>
        (a.rarity === 'unknown') - (b.rarity === 'unknown') ||
        Number(a.rarity) - Number(b.rarity),
    )
}
</script>
<template>
  <section class="wuwa-panel">
    <header class="cap-title">
      <h2>抽卡历史</h2>
      <button v-if="!imageMode" class="ui-button small-button" type="button" :disabled="busy || !accountKey"
        title="仅点击后读取剪贴板，核对当前账号和区服后提交官方链接预览，确认后才写入"
        @click="fromClipboard">剪贴板预览</button>
    </header>
    <details v-if="!imageMode" class="wuwa-import" :open="importOpen" @toggle="importOpen = $event.target.open">
      <summary>导入记录</summary>
      <div class="wuwa-import-body">
        <p class="wuwa-meta">授权链接仅用于本次导入，用后清空；记录保存在{{ cloudMode ? '当前账号' : '本机' }}。</p>
        <form class="toolbar wuwa-import-row" @submit.prevent="importUrl">
          <input
            class="grow"
            type="password"
            autocomplete="off"
            spellcheck="false"
            aria-label="官方记录授权链接"
            :disabled="busy"
            :value="url"
            @input="url = $event.target.value;linkPreview = null"
            placeholder="粘贴官方记录授权链接，不保存到浏览器"
          /><button
            type="submit"
            class="ui-button small-button primary"
            :disabled="busy || !url.trim()"
            @click.prevent="importUrl"
          >
            预览链接
          </button>
        </form>
        <div v-if="linkPreview" class="wuwa-notice">
          <p>官方记录预览 · 收到 {{ linkPreview.received }} 条 · 新增 {{ linkPreview.new_records }} 条 · 重复 {{ linkPreview.duplicates }} 条；尚未写入。</p>
          <p v-if="linkPreview.failed_pools?.length" class="wuwa-warning">部分卡池读取失败 {{ linkPreview.failed_pools.join('、') }}，本次仅确认成功部分。</p>
          <button class="ui-button small-button primary" :disabled="busy" @click="confirmUrl">确认导入链接预览</button>
        </div>
        <WuwaGachaImport :account-key="accountKey" @imported="outcome=$event;load(0)" />
      </div>
    </details>
    <p v-if="busy" role="status" class="wuwa-meta">正在处理记录…</p>
    <p v-if="error" class="wuwa-error" role="alert">{{ error }}</p>
    <div v-if="outcome" class="wuwa-notice" role="status">
      <p>
        收到 {{ value(outcome.received) }} 条 · 新增
        {{ value(outcome.inserted) }} 条
      </p>
      <p v-if="outcome.state === 'need_import'">
        本次未获得记录；已有档案保持不变。
      </p>
      <p v-if="list(outcome.failed_pools).length" class="wuwa-warning">
        部分卡池导入失败：{{
          outcome.failed_pools.join('、')
        }}。仅保存成功部分。
      </p>
    </div>
    <p v-if="imageMode" class="wuwa-meta">已导入记录 {{ archive?.total ?? '未知' }} 抽 · 本次明细 {{ list(archive?.items).length }} 条；更多明细可在看板查看。</p>
    <template v-if="archive"
      ><p v-if="archive.state === 'need_import'" class="wuwa-notice">
        暂无抽卡记录，请通过上方链接或文件导入。
      </p>
      <details v-if="!imageMode" data-render-collapsed><summary>导入详情</summary><p class="wuwa-coverage">
        <span class="wuwa-meta" role="heading" aria-level="3">覆盖范围</span>
        <span v-if="!archive.coverage?.complete" class="badge badge-stale">不完整历史</span>
        <span class="wuwa-range"
          >{{ sourceTime(archive.coverage?.earliest) }} —
          {{ sourceTime(archive.coverage?.latest) }}</span
        >
        <InfoHint
          text="仅统计已导入记录，未导入或已过保留期的记录不在其中。记录时间沿用原始时区，导入时间为北京时间。"
        />
        <span class="wuwa-meta wuwa-coverage-end"
          >最近导入 {{ stamp(archive.coverage?.imported_at) }} · 来源
          {{ gachaSource(archive.coverage?.source) }}</span
        >
        <span
          v-if="list(archive.coverage?.failed_pools).length"
          class="badge badge-danger"
          >未完整获取卡池 {{ archive.coverage.failed_pools.join('、') }}</span
        >
      </p></details>
      <div v-if="list(archive.pools).length" class="wuwa-bento gacha-overview">
        <section class="wuwa-panel span-4 is-hero gacha-total">
          <header class="cap-title"><h3>已导入记录</h3></header>
          <p class="gacha-count"><b>{{ value(archive.total) }}</b><small>抽</small></p>
          <ul class="chip-list">
            <li class="chip">五星 <b>{{ value(archive.gold_total) }}</b></li>
            <li v-if="goldShare" class="chip">五星占比 <b>{{ goldShare }}</b></li>
          </ul>
        </section>
        <section class="wuwa-panel span-4">
          <header class="cap-title"><h3>稀有度分布</h3></header>
          <DonutChart v-if="rarityParts.length" :segments="rarityParts" label="已导入记录的稀有度分布" :size="112" :stroke="14">
            <small class="ring-cap">稀有度</small>
          </DonutChart>
          <p v-else class="wuwa-muted">暂无稀有度记录</p>
        </section>
        <section class="wuwa-panel span-4">
          <header class="cap-title"><h3>各池抽数</h3></header>
          <BarChart :items="pullBars" label="各卡池已导入抽数" unit=" 抽" :height="112" />
        </section>
      </div>
      <GachaAnalytics v-if="!imageMode && archive?.analytics" :key="accountKey" :data="archive.analytics" rarity="五星" hint="可在上方「导入记录」补全。" />
      <WuwaGachaSummary :archive="archive" :image-mode="imageMode" />
      <section class="wuwa-section">
        <h3 class="wuwa-subhead">
          各池统计<span class="wuwa-meta"
            >已导入记录 {{ value(archive.total) }} 抽</span
          >
        </h3>
        <div v-if="list(archive.pools).length" class="wuwa-tiles wuwa-pools">
          <article
            v-for="pool in list(archive.pools)"
            :key="pool.pool"
            class="wuwa-tile"
          >
            <header class="wuwa-tile-head">
              <h4>{{ pool.name || `卡池 ${pool.pool}` }}</h4>
              <span class="wuwa-tile-end wuwa-pool-total"
                ><b>{{ value(pool.total) }}</b> 抽</span
              >
            </header>
            <template v-if="rarities(pool).length">
              <div class="stack-bar" aria-hidden="true">
                <i
                  v-for="r in rarities(pool)"
                  v-show="r.size"
                  :key="r.rarity"
                  :style="{ flex: r.size, '--series': r.series }"
                ></i>
              </div>
              <ul class="legend">
                <li
                  v-for="r in rarities(pool)"
                  :key="r.rarity"
                  :style="{ '--series': r.series }"
                >
                  {{ r.label }} <b>{{ r.count }}</b>
                </li>
              </ul>
            </template>
          </article>
        </div>
      </section>
      <section class="wuwa-section">
        <h3 class="wuwa-subhead">
          五星记录<span class="wuwa-meta"
            >共 {{ value(archive.gold_total) }} 条</span
          >
        </h3>
        <template v-if="imageMode"><section v-for="group in goldGroups" :key="group.key" class="wuwa-section wuwa-pool-records"><h4 class="wuwa-subhead">{{ group.name }}</h4><WuwaDrawTable :rows="group.rows" :pool-names="poolNames" image-mode /></section><p v-if="!goldGroups.length" class="empty">暂无五星记录</p></template>
        <HRail v-else-if="goldRail.length" label="最近五星记录" class="gold-rail">
          <article v-for="(row, i) in goldRail" :key="row.draw_id || i" class="gold-card" :class="{ 'is-latest': i === 0 }">
            <WuwaIcon :src="gachaItemIcon(row)" :name="row.name || '五星'" size="large" />
            <strong>{{ row.name || '名称未知' }}</strong>
            <span class="wuwa-meta">{{ poolNames[row.pool] || value(row.pool) }}</span>
            <span class="wuwa-meta">{{ sourceTime(row.time) }}</span>
            <span v-if="i === 0" class="badge gold-latest">最近一次</span>
          </article>
        </HRail>
        <WuwaDrawTable v-if="!imageMode" :rows="list(archive.gold)" :pool-names="poolNames" />
      </section>
      <details open class="wuwa-section wuwa-records-all">
        <summary>{{ imageMode ? '已导入记录（本次读取）' : '全部记录（当前页）' }}</summary>
        <template v-if="imageMode"><section v-for="group in recordGroups" :key="group.key" class="wuwa-section wuwa-pool-records"><h4 class="wuwa-subhead">{{ group.name }}</h4><WuwaDrawTable :rows="group.rows" :pool-names="poolNames" image-mode /></section><p v-if="!recordGroups.length" class="empty">暂无记录</p></template>
        <WuwaDrawTable v-else :rows="list(archive.items)" :pool-names="poolNames" />
      </details>
      <nav v-if="!imageMode" class="wuwa-pager" aria-label="抽卡档案分页">
        <button
          type="button"
          class="ui-button small-button"
          :disabled="busy || offset === 0"
          @click="load(Math.max(0, offset - 50))"
        >
          上一页</button
        ><span
          >第 {{ Math.floor(offset / 50) + 1 }} 页<InfoHint
            text="五星记录与全部记录两个列表分别分页。"
        /></span
        ><button
          type="button"
          class="ui-button small-button"
          :disabled="
            busy ||
            offset + 50 >= Math.max(archive.total || 0, archive.gold_total || 0, archive.aggregates?.total || 0)
          "
          @click="load(offset + 50)"
        >
          下一页
        </button>
      </nav></template
    ><button
      v-else-if="!busy && !imageMode"
      type="button"
      class="ui-button small-button"
      @click="load()"
    >
      刷新数据
    </button>
  </section>
</template>
