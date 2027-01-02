import ark from './archive-ark-art.json' with { type:'json' }
import rail from './archive-rail-art.json' with { type:'json' }

// An imported name/ID is only a lookup key, never an image URL or a path.
// The two publisher sites use different punctuation for the same Chinese name.
const arkIds = new Map(Object.entries(ark.ids).map(([name,id]) => [id, ark.avatars[name]]))
const dot = name => name.replace(/[•・]/gu,'·')
const railNames = new Map(Object.entries(rail.avatars).map(([name,url]) => [dot(name),url]))
export function archivePortrait(game, row) {
  if (typeof row?.name !== 'string') return ''
  if (game === 'star_rail') return railNames.get(dot(row.name)) || ''
  if (game !== 'arknights') return ''
  const fromId = arkIds.get(row.itemId)
  const byName = Object.hasOwn(ark.avatars,row.name) && ark.avatars[row.name]
  return fromId && byName && fromId !== byName ? '' : (fromId || byName || '')
}
