import { nteArt, nteNamed } from '../../app/art.js'
import { list } from './model.js'

/** The speed a car is known for, apart from its unit. null when the source gave none, or a placeholder below zero. */
export function topSpeed(entry) {
  const stat = list(entry?.base).find(row => /极速|时速/.test(row.name || '')), found = /^\s*(\d+(?:\.\d+)?)\s*(.*?)\s*$/.exec(String(stat?.value ?? ''))
  return found ? { value: found[1], unit: found[2] } : null
}
export const isShown = (entry, showId) => showId != null && String(entry.id) === String(showId)
const RANK = { true: 0, null: 1, false: 2 }
/** Owned first, then those the source says nothing about, then the rest; each in the order of the source. */
export const ownedFirst = entries => [...entries].sort((a, b) => RANK[a.owned ?? null] - RANK[b.owned ?? null])
/** Beside the picture: the car on display and the fastest owned ones. Below it: whatever else is not known to be missing. */
export function garageOf(entries, showId) {
  const display = entries.find(entry => isShown(entry, showId)) || null, owned = entries.filter(entry => entry.owned === true && entry !== display)
  const speed = entry => Number(topSpeed(entry)?.value ?? -1)
  const beside = [...(display ? [display] : []), ...owned.sort((a, b) => speed(b) - speed(a))].slice(0, 4)
  const rest = ownedFirst(entries.filter(entry => !beside.includes(entry)))
  return { display, beside, rest: rest.filter(entry => entry.owned !== false), missing: rest.filter(entry => entry.owned === false) }
}
/** What is known of a house's furniture. Pieces the source says nothing about make the count a lower bound. */
export function furnitureOf(entry) {
  const all = list(entry?.furniture), have = all.filter(item => item.owned === true).length, unknown = all.some(item => item.owned == null)
  return all.length ? { have, total: all.length, text: `家具 ${unknown ? '≥' : ''}${have} / ${all.length}` } : null
}
/** The characters a team's title and text name, as they appear. The source has no list of members, so this is no claim of being complete. */
export function membersOf(entry) {
  const text = `${entry?.name || ''}\n${entry?.description || ''}`, seen = new Set()
  return nteNamed(text).map(name => ({ name, at: text.indexOf(name), card: nteArt(name), poster: nteArt(name, 'poster') })).sort((a, b) => a.at - b.at)
    .filter(row => !seen.has(row.card) && seen.add(row.card)).slice(0, 4)
}
