import { catalogNames } from './guide-icons.js'

const FIRST = /[；;。\n]/
/** The words of a block whose pictures stand above it. Teams and weapons name alternatives later on: only the first sentence with a name counts. */
export function pictured(guide, block) {
  const words = block.parts, found = new Map()
  const add = text => { const list = catalogNames(guide, block.key, text); for (const row of list) if (!found.has(row.name)) found.set(row.name, row); return list.length }
  block.listed.forEach(add)
  if (['teams', 'weapons'].includes(block.key)) words.slice(0, 1).flatMap(text => text.split(FIRST)).some(text => add(text))
  else words.forEach(add)
  return [...found.values()]
}
