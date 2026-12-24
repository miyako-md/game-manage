import manifest from '../../../src/game_assistant/web_art.json' with { type: 'json' }
import { firstPicture } from './pictures.js'

const ROLES = { wuthering_waves: manifest.wuwa.roles, nte: manifest.nte.roles, endfield: manifest.endfield.roles }
const PREFIX = { wuthering_waves: 'wuwa-', nte: 'nte-', endfield: 'endfield-' }
const roleOf = (game, art) => Object.hasOwn(ROLES[game] || {}, art || '') ? ROLES[game][art] : null
/** The name of a character's kept picture: full, card, poster, scene or smoke; '' when there is none. */
export const artOf = (game, art, kind) => { const role = roleOf(game, art); return role && (kind === 'card' || kind === 'poster' || role[kind]) ? `${PREFIX[game]}${kind}-${role.id}` : '' }

/** Behind a character without a picture of its own ground. */
const GROUND = { wuthering_waves: ['scene-wuwa-place-8', '50% 40%'], nte: ['scene-nte-city-1', '50% 40%'], endfield: ['scene-endfield-dam', '50% 40%'] }
/** Behind the splash art of 终末地. It is a large face, so it needs a picture that covers it. */
const STEEL = ['scene-endfield-steel', '50% 50%']

const px = value => `${Math.round(value)}px`
const place = (left, top, width) => ({ left: px(left), top: px(top), width: px(width), height: 'auto' })
const clamp = (value, low, high) => Math.min(high, Math.max(low, value))
// The middle of a head: beside the name.
const HEAD = 780

/** Where a whole figure of 鸣潮 stands: its head as large as in the approved picture, its feet below the edge. `crop` is the head on the 1200 px original. */
function figure(role) {
  if (role.hero) return place(...role.hero)
  const [middle, top, width] = role.crop, scale = clamp(440 / width, .98, 1.12)
  return place(HEAD - middle * scale, clamp(40 - top * scale, 1150 - 1200 * scale, 30), 1200 * scale)
}

/** The same for the splash art of 终末地, cut to `box`; `head` is the middle of the face. */
export function splash(role, { x, y, high, zoom = 1 }) {
  const scale = (role.scale || .797) * zoom, [left, top, right] = role.box
  return place(x - (role.head[0] - left) * scale, Math.min(high, y - role.head[1] * scale) + top * scale, (right - left) * scale)
}

/** The poster of 异环 is cut round the head as far as its edge allows, so the head is not always in the middle. */
function poster(role, letters) {
  const middle = role.at[0] / 1000, right = Math.min(1, Math.max(.68, middle + .34)), inside = (middle - (right - .68)) / .68
  // A longer name ends further right, and the head has to make room for it.
  return { left: px(letters < 3 ? -215 : Math.min(0, (letters === 3 ? 680 : 740) - inside * 1330)) }
}

/**
 * The picture at the top of one character, best first: the whole figure, the card, the official portrait on a ground
 * of the game, or only the ground. `letters` is the length of the name.
 */
export function heroPicture(pictures, game, art, fallback, letters) {
  const role = roleOf(game, art), find = (...names) => names.some(Boolean) ? firstPicture(pictures, ...names) : ''
  const whole = role && find(artOf(game, art, game === 'nte' ? 'poster' : 'full')), ground = place => ({ ground: find(place[0]), at: place[1] })
  if (whole) {
    if (game === 'nte') return { kind: 'poster', src: whole, style: poster(role, letters) }
    if (game === 'endfield') return { kind: 'figure', src: whole, ...ground(role.scale ? GROUND.endfield : STEEL), style: splash(role, { x: 761, y: 420, high: 30 }) }
    return { kind: 'figure', src: whole, smoke: find(artOf(game, art, 'smoke')), style: figure(role) }
  }
  const card = game !== 'endfield' && role && find(artOf(game, art, 'card'))
  if (card) return { kind: 'card', src: card, ...ground(GROUND[game]) }
  const face = fallback && find(fallback)
  return face ? { kind: 'face', src: face, ...ground(GROUND[game]) } : { kind: 'none', src: '', ...ground(GROUND[game]) }
}

/** The top of a guide: a painting of the character, or its figure on a dark ground. */
export function guidePicture(pictures, game, art, fallback) {
  const role = roleOf(game, art), find = (...names) => names.some(Boolean) ? firstPicture(pictures, ...names) : ''
  const scene = role && game !== 'endfield' && find(artOf(game, art, game === 'nte' ? 'poster' : 'scene'))
  if (scene) return { kind: 'scene', src: scene, style: { objectPosition: game === 'nte' ? '50% 0' : '50% 34%' } }
  const whole = role && game !== 'nte' && find(artOf(game, art, 'full')), back = role?.box && !role.scale ? [STEEL[0], '50% 30%'] : GROUND[game], behind = { ground: find(back[0]), at: back[1] }
  if (whole) return { kind: 'figure', src: whole, ...behind, style: game === 'endfield' ? splash(role, { x: 737, y: 243, high: 10, zoom: .81 }) : place(HEAD - role.crop[0] * 320 / role.crop[2], 60 - role.crop[1] * 320 / role.crop[2], 1200 * 320 / role.crop[2]) }
  const face = fallback && find(fallback)
  return face ? { kind: 'face', src: face, ...behind } : { kind: 'none', src: '', ...behind }
}
