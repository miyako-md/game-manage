import { isCloudMode } from './http-client.js'

/**
 * The starred characters of one game: { key, load, save }. Every user and character has an entry of its own. `scope` is
 * { user_id, account_id, role_id } in the cloud and the account id in the local edition; without it nothing is stored.
 */
export function favoritesOf(game) {
  function key(scope) {
    if (isCloudMode()) {
      const parts = ['user_id', 'account_id', 'role_id']
      if (!scope || typeof scope !== 'object' || parts.some(part => typeof scope[part] !== 'string' || !scope[part].trim())) return null
      return `game-manage:cloud:${game}:${parts.map(part => encodeURIComponent(scope[part])).join(':')}:favorites:v1`
    }
    return typeof scope === 'string' && scope.trim() ? `game-manage:${game}:${encodeURIComponent(scope.trim())}:favorites:v1` : null
  }
  function load(scope, storage) {
    const name = key(scope)
    if (!name) return { ids: [], error: null }
    try {
      const source = storage ?? globalThis.localStorage
      if (!source) throw Error('Storage unavailable')
      const raw = source.getItem(name)
      if (raw === null) return { ids: [], error: null }
      const ids = JSON.parse(raw)
      if (!Array.isArray(ids) || ids.some(id => typeof id !== 'string')) throw Error('Invalid favorites')
      return { ids: [...new Set(ids)], error: null }
    } catch { return { ids: [], error: '收藏读取失败，当前收藏仅在本次页面保留。' } }
  }
  function save(scope, ids, storage) {
    const name = key(scope)
    if (!name) return { error: null }
    try {
      const source = storage ?? globalThis.localStorage
      if (!source) throw Error('Storage unavailable')
      source.setItem(name, JSON.stringify([...new Set(ids)]))
      return { error: null }
    } catch { return { error: '收藏保存失败，当前收藏仅在本次页面保留。' } }
  }
  return { key, load, save }
}
