import { firstPicture, scene } from './pictures.js'
import { GAMES } from './games.js'
import { artOf, splash } from './portrait.js'
import { isReport, reportTop } from './report-sheet.js'
import manifest from '../../../src/game_assistant/web_art.json' with { type: 'json' }

/** Behind a character of 终末地, and where its figure stands: as approved for the pulls and for the plan. */
const STAND = {
  pulls: { back: 'scene-endfield-steel', light: .42, place: { x: 751, y: 265, high: 30, zoom: .833 } },
  plan: { back: 'scene-endfield-dam', light: .5, place: { x: 795, y: 310, high: 30, zoom: .954 } },
}
/** Where a painting of 鸣潮 is cut. */
const CUT = { pulls: '50% 30%', plan: '50% 34%' }
/** The place a trial shows; nobody was asked for in it. */
const TRIAL = { wuthering_waves: ['scene-wuwa', '50% 30%'], nte: ['scene-nte-city-3', '50% 40%'], endfield: ['scene-endfield-dam', '50% 40%'] }
const PLACE = { wuthering_waves: '50% 30%', nte: '52% 0', endfield: '30% 40%' }

/** The top of a picture about draws: the character it is about, else a scene of the game. */
export function drawHero(pictures, kind, game, art = '') {
  if (isReport(kind)) return reportTop(pictures, kind, game)
  if (kind === 'trial') { const [name, at] = TRIAL[game]; return { src: scene(pictures, name, GAMES[game].scene), at } }
  const name = artOf(game, art, { wuthering_waves: 'scene', nte: 'poster', endfield: 'full' }[game]), found = name && firstPicture(pictures, name)
  if (found && game === 'endfield') {
    const { back, light, place } = STAND[kind]
    return { src: scene(pictures, back), at: '50% 30%', light, figure: found, style: splash(manifest.endfield.roles[art], place) }
  }
  return found ? { src: found, at: game === 'nte' ? '50% 4%' : CUT[kind] } : { src: scene(pictures, GAMES[game].scene), at: PLACE[game] }
}

/** The best picture of one character or weapon: the card, the large official one, then its icon. */
export const drawPicture = (pictures, game, row, small = false) => {
  // The avatars of 鸣潮 and 终末地 are cut for a small square; 异环 has only few.
  const card = game === 'endfield' ? '' : artOf(game, row.art, 'card'), choices = (small && game === 'wuthering_waves' ? [row.icon, card] : [card, small ? row.icon : row.big, row.icon]).filter(Boolean)
  return choices.length ? firstPicture(pictures, ...choices) : ''
}

/** A sentence with the commands to send taken out of their marks. */
export const noteLines = notes => notes.reduce((lines, note) => {
  const parts = note.split('`').map((text, index) => ({ text, command: index % 2 === 1 }))
  if (parts.length > 1 || !lines.length) lines.push(parts)
  else lines[lines.length - 1].push(...parts)
  return lines
}, [])

/** One mark per pull. After the last one follow those that are still certain to be needed. */
export function drawCells({ cells, left, marks }) {
  const found = new Map(marks.map(mark => [mark.pull, mark.hit]))
  return Array.from({ length: cells + left }, (_, index) => ({ number: found.has(index + 1) ? index + 1 : '', look: index >= cells ? 'l' : found.has(index + 1) ? (found.get(index + 1) ? 'u' : 'x') : '' }))
}
