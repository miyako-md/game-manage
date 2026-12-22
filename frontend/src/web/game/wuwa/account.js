import { collectionState } from '../../../snapshot-state.js'

/** The game account a payload names, as "role:server"; '' when it names none. */
export function ownerOf(capability, payload) {
  const owner = capability === 'account' ? payload?.extra : Array.isArray(payload) ? payload.find(row => row?.extra?.account_role_id)?.extra : payload
  const id = owner?.account_role_id ?? owner?.role_id
  return id != null && owner.server_id != null ? `${id}:${owner.server_id}` : ''
}
/**
 * The guard for private data. Every part is read on its own, so one may still belong to the account
 * that was bound before; a payload that names another account than the profile is not shown.
 */
export function ownSnapshots(snapshots) {
  const { account } = snapshots, key = ownerOf('account', account?.payload)
  return Object.fromEntries(Object.entries(snapshots).map(([cap, snapshot]) => {
    const owner = ownerOf(cap, snapshot?.payload)
    return [cap, owner && owner !== key ? { ...snapshot, payload: null, reading: !!account?.reading && !account.payload } : snapshot]
  }))
}
/** Whether a snapshot is current enough to call something full or finished. */
export const trusted = snapshot => !!snapshot && !snapshot.stale && !snapshot.readError && collectionState(snapshot) !== 'failed'
