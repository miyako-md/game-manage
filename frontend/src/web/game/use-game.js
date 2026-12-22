import { computed, inject, provide } from 'vue'
import { accountCapabilities } from '../../accounts-api.js'
import { PUBLIC_CAPABILITIES, gameOf } from '@/app/games.js'
import { useWorkspace } from '@/app/workspace.js'

const KEY = Symbol('game')

/**
 * What a tab works with: the selected character of one game and its cached data.
 * Every tab is mounted anew when the character, its authorization or the user changes, so a tab
 * keeps no data of its own across them; its requests still have to drop answers after unmounting.
 */
export function provideGame(game_id) {
  const workspace = useWorkspace(), { state } = workspace
  const capabilities = computed(() => {
    const sources = Object.values(state.sources)
    return [...new Set((sources.length ? sources : state.selected ? [{ account: state.selected }] : []).flatMap(source => accountCapabilities(source.account)))]
  })
  // reading: a request runs and nothing is shown yet or the shown data is older; readError: the request failed, older data stays.
  const snapshots = computed(() => ({
    ...Object.fromEntries(capabilities.value.map(cap => [cap, {
      ...state.snapshots[cap], reading: state.readStates[cap]?.status === 'loading' || (!state.snapshots[cap] && !state.readStates[cap]),
      readError: state.readStates[cap]?.status === 'error' ? state.readStates[cap].error : '',
    }])),
    ...workspace.publicSnapshots.value[game_id],
  }))
  const game = {
    id: game_id, name: gameOf(game_id).display_name, capabilities, snapshots,
    /** { capability: snapshot }; a payload is null until something was read. */
    payload: cap => snapshots.value[cap]?.payload ?? null,
    account: computed(() => state.selected), role: computed(() => state.role), character: workspace.selected,
    /** Endfield only: { hypergryph?, skland? } → { account, role, fallback? }, and their snapshots by provider and capability. */
    sources: computed(() => state.sources), sourceSnapshots: computed(() => state.sourceSnapshots),
    /** Names this user's character in browser storage. Never contains a credential. */
    scope: computed(() => ({ user_id: workspace.user.value, account_id: state.selected?.account_id, role_id: state.role, provider: state.selected?.provider })),
    publicSnapshots: computed(() => workspace.publicSnapshots.value[game_id] || {}),
    allCapabilities: computed(() => [...capabilities.value, ...PUBLIC_CAPABILITIES]),
    user: workspace.user, isAdmin: workspace.isAdmin, now: workspace.now, syncing: workspace.syncing, sync: workspace.sync,
    route: workspace.route, replaceQuery: workspace.replaceQuery, openEvent: workspace.openEvent, workspace,
  }
  provide(KEY, game)
  return game
}
export const useGame = () => inject(KEY)
