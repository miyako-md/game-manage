<script setup>
import { computed, ref, watch } from 'vue'
import { ArrowLeftIcon, BookOpenIcon } from '@lucide/vue'
import { gameAddress } from '@/app/router.js'
import { Button } from '@/components/ui/button'
import { useGame } from '../use-game.js'
import CompareSheet from './CompareSheet.vue'
import GuideBrowser from './GuideBrowser.vue'
import RoleSheet from './RoleSheet.vue'
import RosterBlock from './RosterBlock.vue'
import { useFavorites } from '../favorites.js'
import { useGuideCatalog } from './guides.js'
import { list, roleKey } from './model.js'
import { characterId } from '../../../character-search.js'

const { snapshots, scope, route, workspace } = useGame()
const roles = computed(() => { const payload = snapshots.value.roles?.payload; return payload?.schema_version === 1 ? list(payload.entries) : [] })
const favorites = useFavorites('nte', scope.value), catalog = useGuideCatalog()

// The address names the open half (`guides` or `characters`), so reloading and going back keep it. On the page with everything it is only remembered here.
const asked = computed(() => route.value.query.get('tab')), own = computed(() => ['characters', 'guides'].includes(asked.value)), local = ref('characters')
const view = computed(() => own.value ? asked.value : local.value)
function turn(next) { if (next === view.value) return; if (own.value) workspace.go(gameAddress('nte', next)); else local.value = next }

// An open panel follows new readings of the same character and closes when the character is gone.
const openedKey = ref(''), part = ref('panel')
const opened = computed(() => roles.value.find(role => roleKey(role, roles.value) === openedKey.value) || null)
function open(role, tab = 'panel') { openedKey.value = roleKey(role, roles.value); part.value = tab }
const openOwned = id => { const role = roles.value.find(row => characterId(row) === id); if (role) open(role) }

// Comparing: either cards are chosen in the list, or the open panel names the other one.
const choosing = ref(false), chosen = ref([]), comparing = ref(false)
const compared = computed(() => chosen.value.map(key => roles.value.find(role => roleKey(role, roles.value) === key)).filter(Boolean))
function compare(role) {
  const key = roleKey(role, roles.value)
  if (chosen.value.includes(key)) chosen.value = chosen.value.filter(other => other !== key)
  else if (chosen.value.length < 4) chosen.value = [...chosen.value, key]
}
function choose(on) { choosing.value = on; chosen.value = [] }
function compareWith(other) { choose(false); compare(opened.value); compare(other); comparing.value = true }
watch(roles, rows => { chosen.value = chosen.value.filter(key => rows.some(role => roleKey(role, rows) === key)); if (openedKey.value && !opened.value) openedKey.value = '' })
watch(() => compared.value.length, count => { if (count < 2) comparing.value = false })
</script>
<template>
  <div class="flex flex-col gap-6">
    <template v-if="view === 'guides'"><Button variant="outline" class="self-start" @click="turn('characters')"><ArrowLeftIcon data-icon="inline-start" />我的角色</Button><GuideBrowser :catalog="catalog" :roles="roles" @role="openOwned" /></template>
    <RosterBlock v-else :roles="roles" :favorites="favorites" :choosing="choosing" :chosen="chosen" :compared="compared" @open="open" @choose="choose" @compare="compare" @show="comparing = true" @guides="turn('guides')" />
    <!-- The guides are public: they stay in reach while there is no roster with its own button. -->
    <Button v-if="view !== 'guides' && !roles.length && !snapshots.roles?.reading" variant="outline" class="self-start" @click="turn('guides')"><BookOpenIcon data-icon="inline-start" />角色攻略</Button>
    <RoleSheet v-model:part="part" :role="opened" :roles="roles" :favorites="favorites" :catalog="catalog" @close="openedKey = ''" @role="openOwned" @compare="compareWith" @browse="openedKey = ''; turn('guides')" />
    <CompareSheet v-model:open="comparing" :roles="compared" @remove="compare" />
  </div>
</template>
