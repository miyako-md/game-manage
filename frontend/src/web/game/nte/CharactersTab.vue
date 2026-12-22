<script setup>
import { computed, ref, shallowRef, watch } from 'vue'
import { gameAddress } from '@/app/router.js'
import { Tabs, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { useGame } from '../use-game.js'
import CompareSheet from './CompareSheet.vue'
import GuideBrowser from './GuideBrowser.vue'
import RoleSheet from './RoleSheet.vue'
import RosterBlock from './RosterBlock.vue'
import { useFavorites } from './favorites.js'
import { useGuideCatalog } from './guides.js'
import { list, roleKey } from './model.js'
import { characterId } from '../../../character-search.js'

const { snapshots, scope, route, workspace } = useGame()
const roles = computed(() => { const payload = snapshots.value.roles?.payload; return payload?.schema_version === 1 ? list(payload.entries) : [] })
const favorites = useFavorites(scope.value), catalog = useGuideCatalog()

// The address names the open half (`guides` or `characters`), so reloading and going back keep it. On the page with everything it is only remembered here.
const asked = computed(() => route.value.query.get('tab')), own = computed(() => ['characters', 'guides'].includes(asked.value)), local = ref('characters')
const view = computed(() => own.value ? asked.value : local.value)
function turn(next) { if (next === view.value) return; if (own.value) workspace.go(gameAddress('nte', next)); else local.value = next }

// An open sheet follows new readings of the same character and closes when the character is gone.
const openedKey = ref(''), part = ref('panel')
const opened = computed(() => roles.value.find(role => roleKey(role, roles.value) === openedKey.value) || null)
function open(role, tab = 'panel') { openedKey.value = roleKey(role, roles.value); part.value = tab }
const openOwned = id => { const role = roles.value.find(row => characterId(row) === id); if (role) open(role) }

const chosen = ref([]), comparing = shallowRef(false)
const compared = computed(() => chosen.value.map(key => roles.value.find(role => roleKey(role, roles.value) === key)).filter(Boolean))
function compare(role) {
  const key = roleKey(role, roles.value)
  if (chosen.value.includes(key)) chosen.value = chosen.value.filter(other => other !== key)
  else if (chosen.value.length < 4) chosen.value = [...chosen.value, key]
}
watch(roles, rows => { chosen.value = chosen.value.filter(key => rows.some(role => roleKey(role, rows) === key)); if (openedKey.value && !opened.value) openedKey.value = '' })
watch(() => compared.value.length, count => { if (count < 2) comparing.value = false })
</script>
<template>
  <div class="flex flex-col gap-6">
    <Tabs :model-value="view" @update:model-value="turn"><TabsList aria-label="角色栏目的内容"><TabsTrigger value="characters" class="px-3">我的角色</TabsTrigger><TabsTrigger value="guides" class="px-3">角色攻略</TabsTrigger></TabsList></Tabs>
    <GuideBrowser v-if="view === 'guides'" :catalog="catalog" :roles="roles" @role="openOwned" />
    <RosterBlock v-else :roles="roles" :favorites="favorites" :chosen="chosen" :compared="compared" @open="open" @compare="compare" @clear="chosen = []" @show="comparing = true" />
    <RoleSheet v-model:part="part" :role="opened" :roles="roles" :favorites="favorites" :catalog="catalog" @close="openedKey = ''" @role="openOwned" @browse="openedKey = ''; turn('guides')" />
    <CompareSheet v-model:open="comparing" :roles="compared" @remove="compare" />
  </div>
</template>
