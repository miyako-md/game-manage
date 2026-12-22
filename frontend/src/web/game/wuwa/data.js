import { computed } from 'vue'
import { list } from '../../../wuwa-display.js'
import { useGame } from '../use-game.js'
import { ownSnapshots, ownerOf } from './account.js'

/** The game, its snapshots behind the guard, and the account the archives have to answer for. */
export function useWuwa() {
  const game = useGame()
  const snaps = computed(() => ownSnapshots(game.snapshots.value)), accountKey = computed(() => ownerOf('account', game.snapshots.value.account?.payload))
  const roles = computed(() => list(snaps.value.roles?.payload)), roleNames = computed(() => Object.fromEntries(roles.value.map(role => [role.role_id, role.name])))
  return { ...game, snaps, accountKey, roles, roleNames }
}
