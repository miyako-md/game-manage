<script setup>
import { computed, ref } from 'vue'
import { ClipboardPasteIcon, UploadIcon } from '@lucide/vue'
import { list, value } from '../../../wuwa-display.js'
import { newest, wuwaArt } from '@/app/art.js'
import { Button } from '@/components/ui/button'
import DataState from '@/components/DataState.vue'
import Notice from '@/components/Notice.vue'
import DrawPlanner from '@/tools/DrawPlanner.vue'
import PullInvite from '@/tools/PullInvite.vue'
import PullRound from '@/tools/PullRound.vue'
import PullScreen from '@/tools/PullScreen.vue'
import { cardsOf, figuresOf, roundOf } from '@/tools/pulls.js'
import GachaImport from './GachaImport.vue'
import GachaRecords from './GachaRecords.vue'
import { useArchive } from './archive.js'
import { useWuwa } from './data.js'
import { poolList, poolNames } from './gacha.js'
import { goldPulls, ownedCards, rounds, summaryPulls } from './pulls.js'

/** How far the current round is, the latest five-stars, then the plan and the records. */
const { snaps, accountKey, roles, now, id } = useWuwa()
const records = useArchive(() => accountKey.value), { archive, offset, busy, error, outcome, empty, load } = records
const rules = ref(null), chosen = ref(''), importing = ref(false), importer = ref(null)
const pools = computed(() => rounds(archive.value, rules.value)), round = computed(() => roundOf(pools.value, chosen.value))
const pulled = computed(() => cardsOf(goldPulls(archive.value, rules.value))), summed = computed(() => archive.value?.total ? [] : cardsOf(summaryPulls(archive.value, rules.value))), owned = computed(() => ownedCards(roles.value))
function imported(result) { outcome.value = result; importing.value = false; load(0) }
function paste() { outcome.value = null; importing.value = true; importer.value.paste() }
const POINTS = [['这一轮垫了多少抽', '各个卡池分开计算'], ['离保底最多还要多少抽', '按卡池的保底上限计算'], ['每个五星用了多少抽', '抽得少的是绿色，抽得多的是红色']]
</script>
<template>
  <div class="flex flex-col gap-8">
    <div v-if="error || outcome" class="flex flex-col gap-3">
      <Notice v-if="error" tone="error" :title="archive ? '操作没有完成' : '抽卡记录读取失败'">{{ error }}<template #action><Button size="sm" variant="outline" :disabled="busy" @click="load(offset)">重新读取</Button></template></Notice>
      <Notice v-if="outcome" :title="outcome.state === 'need_import' ? '这次没有得到记录，已有的档案不变' : `收到 ${value(outcome.received)} 条，新增 ${value(outcome.inserted)} 条`"><template v-if="list(outcome.failed_pools).length">部分卡池没有读到：{{ poolList(outcome.failed_pools, poolNames(archive)) }}。只保存了成功的部分。</template><template #action><Button size="sm" variant="ghost" @click="outcome = null">知道了</Button></template></Notice>
    </div>
    <!-- The archive belongs to one game account, so it waits for the profile that names it. -->
    <DataState v-if="!accountKey" :snapshot="snaps.account" name="账号档案" :empty="!snaps.account?.reading || undefined" empty-text="账号档案没有写明角色和区服，无法读取抽卡记录" :now="now" />
    <PullScreen v-else-if="!archive && busy" :game="id" title="" :cards="[]" busy="正在读取抽卡记录" />
    <PullScreen v-else-if="archive && empty" :game="id" :title="owned.length > 2 ? '你的五星共鸣者' : '最近的五星'" :note="owned.length > 2 ? '导入记录后，这里换成最近抽到的五星' : ''" :cards="owned.length > 2 ? owned : []" :art="[wuwaArt(newest, 'scene')]" empty="导入记录后，这里显示最近抽到的五星">
      <PullInvite title="还没有抽卡记录" text="导入以后，这里就能看到：" :points="POINTS" note="可以用官方记录链接、文件或截图导入。写入之前会先给你看预览。"><Button @click="importing = true"><UploadIcon data-icon="inline-start" />导入记录</Button><Button variant="outline" title="点击后才读取剪贴板。先核对角色和区服，再给出预览，确认后才写入。" @click="paste"><ClipboardPasteIcon data-icon="inline-start" />从剪贴板读取链接</Button></PullInvite>
    </PullScreen>
    <PullScreen v-else-if="archive" :game="id" :title="summed.length ? '汇总里的五星' : '最近的五星'" :note="summed.length ? '抽数由第三方来源提供，没有核对过' : ''" :cards="summed.length ? summed : pulled" :art="[wuwaArt(newest, 'scene')]" empty="导入的记录里还没有五星">
      <PullRound v-if="round" :game="id" :pools="pools" :pool="round.key" :count="round.count" :least="round.least" :cap="round.cap" caption="抽没出五星" :figures="figuresOf(round)" :note="round.note" @update:pool="key => chosen = key" />
      <PullInvite v-else title="这一轮" text="已导入的只有五星汇总，没有逐抽明细，不能计算垫了多少抽。"><Button @click="importing = true"><UploadIcon data-icon="inline-start" />导入逐抽记录</Button></PullInvite>
    </PullScreen>
    <DrawPlanner :game="id" @rules="value => rules = value" />
    <GachaRecords v-if="archive && !empty" :records="records" :account-key="accountKey" @import="importing = true" @paste="paste" />
    <GachaImport v-if="accountKey" ref="importer" v-model:open="importing" :account-key="accountKey" @imported="imported" />
  </div>
</template>
