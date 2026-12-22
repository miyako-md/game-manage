import { computed } from 'vue'
import { useGame } from '../use-game.js'
/** The authorization cannot read new data until the reader signs in to the source again. */
export function useExpired() {
  const { account, capabilities, snapshots } = useGame()
  return computed(() => ['expired', 'auth_expired'].includes(account.value?.state) || capabilities.value.some(cap => [snapshots.value[cap]?.state, snapshots.value[cap]?.poll_status?.state].includes('auth_expired')))
}
