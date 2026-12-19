// Mirrors wuwa_gacha.parse_link, requiring an explicit server for clipboard input.
const regions = new Map([
  ['76402e5b20be2c39f095a152090afddc','com'],
  ...['591d6af3a3090d8ea00d8f86cf6d7501','6eb2a235b30d05efd77bedb5cf60999e',
    '86d52186155b148b5c138ceb41be9650','919752ae5ea09c1ced910dd668a63ffb',
    '10cd7254d57e58ae560b15d51e34b4c'].map(id => [id,'net']),
])

export function cleanWuwaLink(text, accountKey) {
  if (typeof text !== 'string' || text.length > 8192 || typeof accountKey !== 'string') return null
  const raw = text.trim()
  if (/[\s\x00-\x1f\x7f\\]/.test(raw) || !/^https:\/\/[a-z0-9.-]+(?::443)?[/?#]/i.test(raw)) return null
  const [uid, server, extra] = accountKey.split(':')
  const region = regions.get(server)
  if (!region || extra !== undefined || !/^\d+$/.test(uid)) return null
  let url
  try { url = new URL(raw) } catch { return null }
  const api = `gmserver-api.aki-game2.${region}`
  if (![api, `aki-gm-resources.aki-game.${region}`].includes(url.hostname)) return null
  const fragment = new URLSearchParams(url.hash.includes('?') ? url.hash.slice(url.hash.indexOf('?')+1) : '')
  const query = url.searchParams
  if (query.size > 40 || fragment.size > 40) return null
  const one = (...keys) => {
    const values = keys.flatMap(key => [...query.getAll(key), ...fragment.getAll(key)])
    return values.length === 1 ? values[0] : ''
  }
  const token = one('record_id','recordId')
  if (!/^[a-zA-Z0-9_-]{1,512}$/.test(token) || one('player_id','playerId') !== uid ||
      one('server_id','serverId','svr_id') !== server) return null
  const params = new URLSearchParams({record_id:token, player_id:uid, server_id:server})
  return `https://${api}/gacha/record/query?${params}`
}
