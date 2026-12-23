<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { RefreshCwIcon, UploadIcon } from '@lucide/vue'
import { roleId } from '../../../nte-roles.js'
import { collectionState } from '../../../snapshot-state.js'
import { sceneArt } from '@/app/art.js'
import { Button } from '@/components/ui/button'
import DrawPlanner from '@/tools/DrawPlanner.vue'
import PullInvite from '@/tools/PullInvite.vue'
import PullRound from '@/tools/PullRound.vue'
import PullScreen from '@/tools/PullScreen.vue'
import { cardsOf, figuresOf, roundOf } from '@/tools/pulls.js'
import { useGame } from '../use-game.js'
import CommunityBlock from './CommunityBlock.vue'
import LedgerBlock from './LedgerBlock.vue'
import { useExpired } from './expired.js'
import { useLedger } from './ledger.js'
import { communityView, list, show } from './model.js'
import { averages, communityPulls, ledgerPulls, ownedCards, rounds } from './pulls.js'

/**
 * Three sources that never feed each other: the reader's own plan, the community's recent totals, and the imported
 * pulls. Only the imported pulls know how far the current round is; without them the averages stand in its place.
 */
const { snapshots, syncing, sync } = useGame(), expired = useExpired(), ledger = useLedger(), { state } = ledger
onMounted(ledger.read)
const rules = ref(null), chosen = ref(''), importing = ref(false), settled = ref(false)
watch(() => !!(state.summary || state.error), done => { if (done) settled.value = true })
const payload = computed(() => snapshots.value.gacha?.payload?.schema_version === 1 ? snapshots.value.gacha.payload : null), view = computed(() => communityView(payload.value))
// What could not be read is not missing: it is said, and nothing is called empty.
const failed = computed(() => { const gacha = snapshots.value.gacha; return !!(state.error || gacha?.readError || gacha?.error || collectionState(gacha) === 'failed') })
const busy = computed(() => (!payload.value && snapshots.value.gacha?.reading) || !settled.value ? '正在读取抽卡记录' : '')
const roles = computed(() => list(snapshots.value.roles?.payload?.entries)), icons = computed(() => new Map(roles.value.map(role => [roleId(role), role.icon_url])))
const counted = computed(() => rounds(state.summary, state.rules, rules.value)), averaged = computed(() => averages(view.value))
const round = computed(() => roundOf(counted.value, chosen.value)), average = computed(() => averaged.value.find(row => row.key === chosen.value) || averaged.value[0])
const cards = computed(() => cardsOf(view.value.pulls.length ? communityPulls(view.value, icons.value) : ledgerPulls(state.summary, rules.value))), owned = computed(() => cards.value.length ? [] : ownedCards(roles.value))
</script>
<template>
  <div class="flex flex-col gap-8">
    <PullScreen game="nte" :busy="busy" :title="owned.length ? '你的 S 级角色' : '最近的 S 级'" :note="owned.length && !failed ? '还没有出 S 的记录' : ''" :cards="cards.length ? cards : owned" :art="[sceneArt('nte')]" :empty="failed ? '出 S 的记录读取失败' : '还没有出 S 的记录'">
      <PullRound v-if="round" game="nte" :pools="counted" :pool="round.key" :count="round.count" :least="round.least" :cap="round.cap" caption="抽没出 S 级" :figures="figuresOf(round)" :note="round.note" @update:pool="key => chosen = key" />
      <PullRound v-else-if="average" game="nte" title="平均出 S" :pools="averaged" :pool="average.key" :count="average.average" :cap="average.cap" caption="抽出一个 S 级" :figures="[['近期评价', view.title || '没有评价'], ['出 S 次数', show(average.got), average.got == null ? '' : '次']]" :note="state.error ? '账本读取失败，暂时看不到当前垫抽。可以在下面重新读取。' : '社区不提供当前垫抽，导入逐抽记录后能看到。'" @update:pool="key => chosen = key"><Button @click="importing = true"><UploadIcon data-icon="inline-start" />导入记录</Button></PullRound>
      <PullInvite v-else-if="failed" title="抽卡记录读取失败" text="暂时不知道垫了多少抽，也没有平均数。稍后再试。"><Button :disabled="state.loading" @click="ledger.read()"><RefreshCwIcon data-icon="inline-start" />重新读取账本</Button><Button variant="outline" :disabled="syncing || expired" @click="sync('gacha')"><RefreshCwIcon data-icon="inline-start" />同步社区统计</Button></PullInvite>
      <PullInvite v-else title="还没有抽卡记录" text="有了记录，这里就能看到：" :points="[['平均多少抽出 S', '同步社区统计后显示'], ['这一轮垫了多少抽', '导入逐抽记录后显示']]"><Button @click="importing = true"><UploadIcon data-icon="inline-start" />导入记录</Button><Button variant="outline" :disabled="syncing || expired" @click="sync('gacha')"><RefreshCwIcon data-icon="inline-start" />同步社区统计</Button></PullInvite>
    </PullScreen>
    <DrawPlanner game="nte" @rules="value => rules = value" />
    <CommunityBlock />
    <LedgerBlock v-model:importing="importing" :ledger="ledger" />
  </div>
</template>
